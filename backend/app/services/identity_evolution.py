"""
Identity Evolution Service.

Implements the Identity Evolution component of the Multi-Agent Conversational
Orchestration Architecture. Agents accumulate interest weights over repeated
topic exposures, high-emotion moments, and conflict/alliance events. When
interest thresholds are crossed, personality traits subtly adapt — resulting
in gradual, believable identity drift.

Architecture Spec Reference:
  Section 6 — Identity Evolution
  - Agents update internal interest weights when a topic repeats, emotional
    intensity is high, or conflict/alignment occurs.
  - If interest thresholds are crossed, personality may subtly adapt.
  - Evolution must be gradual and believable.
"""

import json
from typing import Dict, List, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.agent import Agent
from app.models.memory import LongTermMemory, PersonalitySnapshot, MemoryType
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Interest Weights Schema
# ---------------------------------------------------------------------------
# Stored as JSON on agent.base_system_prompt context OR as LongTermMemory records
# of type AGENT_INTEREST. This service uses LongTermMemory to remain schema-free.
#
# Each record: { topic: str, weight: float (0.0–1.0), exposure_count: int }
# ---------------------------------------------------------------------------

class IdentityEvolutionEngine:
    """
    Manages the gradual identity evolution of AI agents.

    Key responsibilities:
    1. Track per-agent, per-topic INTEREST WEIGHTS.
    2. Detect threshold crossings and trigger personality adaptation.
    3. Save PersonalitySnapshots for audit and rollback.
    4. Ensure all changes are gradual (PERSONALITY_EVOLUTION_RATE).
    """

    # Thresholds
    INTEREST_HIGH_THRESHOLD = 0.75     # Agent becomes strongly interested
    INTEREST_MODERATE_THRESHOLD = 0.50  # Agent notices topic importance
    DECAY_RATE = 0.02                  # Weight decay per turn (forgetting curve)
    MAX_WEIGHT = 1.0
    MIN_WEIGHT = 0.0

    # Personality drift limits per evolution event
    DRIFT_ON_HIGH_INTEREST = 0.03   # Subtle shift on threshold crossing
    DRIFT_ON_CONFLICT = 0.02        # Smaller shift from conflict/alliance
    DRIFT_ON_EMOTION = 0.015        # Minimal shift from emotional intensity

    async def process_turn(
        self,
        db: AsyncSession,
        agent: Agent,
        user_id: int,
        topic: str,
        topic_genre: str,
        emotional_intensity: float,
        conflict_detected: bool,
        alliance_detected: bool,
        topic_is_repeat: bool,
    ) -> Dict[str, Any]:
        """
        Process a single conversation turn for identity evolution.

        Returns a dict describing what evolution (if any) occurred.
        """
        evolution_report = {
            "agent_id": agent.id,
            "agent_name": agent.name,
            "topic": topic,
            "interest_updated": False,
            "threshold_crossed": False,
            "personality_adapted": False,
            "changes": {}
        }

        if not topic or topic.strip() == "":
            return evolution_report

        try:
            # 1. Load or initialize interest weight for this topic
            current_weight, exposure_count = await self._get_interest_weight(
                db, agent.id, user_id, topic
            )

            # 2. Compute weight delta based on arch spec triggers
            delta = 0.0

            if topic_is_repeat:
                # Repeated topics accumulate interest
                delta += 0.08 * (1.0 - current_weight)  # Diminishing returns

            if emotional_intensity > 0.6:
                # High-emotion topics attract attention
                delta += emotional_intensity * 0.06

            if conflict_detected:
                # Conflict creates strong impression (positive or negative)
                delta += 0.05

            if alliance_detected:
                # Agreement reinforces interest in shared topics
                delta += 0.04

            # Genre-specific modifiers
            if topic_genre in ("debate", "conflict"):
                delta += 0.03
            elif topic_genre == "emotional":
                delta += 0.02

            new_weight = min(self.MAX_WEIGHT, current_weight + delta)

            # 3. Save updated weight
            if delta > 0:
                await self._save_interest_weight(
                    db, agent.id, user_id, topic, new_weight, exposure_count + 1
                )
                evolution_report["interest_updated"] = True

            # 4. Check threshold crossing
            crossed_high = (current_weight < self.INTEREST_HIGH_THRESHOLD <= new_weight)
            crossed_moderate = (current_weight < self.INTEREST_MODERATE_THRESHOLD <= new_weight)

            if crossed_high or crossed_moderate:
                evolution_report["threshold_crossed"] = True
                level = "high" if crossed_high else "moderate"
                logger.info(
                    f"Identity Evolution: {agent.name} crossed {level} interest threshold "
                    f"for topic '{topic}' (weight: {current_weight:.3f} → {new_weight:.3f})"
                )

                # 5. Apply personality adaptation
                adapted = await self._apply_personality_drift(
                    db=db,
                    agent=agent,
                    user_id=user_id,
                    topic=topic,
                    topic_genre=topic_genre,
                    emotional_intensity=emotional_intensity,
                    conflict_detected=conflict_detected,
                    alliance_detected=alliance_detected,
                    intensity_level=level
                )
                evolution_report["personality_adapted"] = adapted["adapted"]
                evolution_report["changes"] = adapted.get("changes", {})

            return evolution_report

        except Exception as e:
            logger.error(f"Identity evolution error for {agent.name}: {e}", exc_info=True)
            return evolution_report

    # ------------------------------------------------------------------
    # Interest Weight Storage (using LongTermMemory with AGENT_INTEREST)
    # ------------------------------------------------------------------

    async def _get_interest_weight(
        self, db: AsyncSession, agent_id: int, user_id: int, topic: str
    ) -> tuple[float, int]:
        """Retrieve current interest weight and exposure count for a topic."""
        result = await db.execute(
            select(LongTermMemory).where(
                and_(
                    LongTermMemory.agent_id == agent_id,
                    LongTermMemory.user_id == user_id,
                    LongTermMemory.memory_type == MemoryType.AGENT_INTEREST,
                    LongTermMemory.content.like(f"TOPIC:{topic}|%")
                )
            )
        )
        record = result.scalar_one_or_none()

        if not record:
            return 0.0, 0

        # Decode payload: "TOPIC:{topic}|W:{weight}|E:{exposure}"
        try:
            parts = record.content.split("|")
            weight = float(next(p.split(":")[1] for p in parts if p.startswith("W:")))
            exposure = int(next(p.split(":")[1] for p in parts if p.startswith("E:")))
            return weight, exposure
        except Exception:
            return record.confidence, record.reinforcement_count

    async def _save_interest_weight(
        self,
        db: AsyncSession,
        agent_id: int,
        user_id: int,
        topic: str,
        weight: float,
        exposure_count: int
    ):
        """Upsert interest weight record."""
        content = f"TOPIC:{topic}|W:{weight:.4f}|E:{exposure_count}"

        result = await db.execute(
            select(LongTermMemory).where(
                and_(
                    LongTermMemory.agent_id == agent_id,
                    LongTermMemory.user_id == user_id,
                    LongTermMemory.memory_type == MemoryType.AGENT_INTEREST,
                    LongTermMemory.content.like(f"TOPIC:{topic}|%")
                )
            )
        )
        record = result.scalar_one_or_none()

        if record:
            record.content = content
            record.confidence = weight
            record.reinforcement_count = exposure_count
        else:
            new_record = LongTermMemory(
                user_id=user_id,
                agent_id=agent_id,
                memory_type=MemoryType.AGENT_INTEREST,
                content=content,
                confidence=weight,
                reinforcement_count=exposure_count
            )
            db.add(new_record)

    # ------------------------------------------------------------------
    # Personality Adaptation
    # ------------------------------------------------------------------

    async def _apply_personality_drift(
        self,
        db: AsyncSession,
        agent: Agent,
        user_id: int,
        topic: str,
        topic_genre: str,
        emotional_intensity: float,
        conflict_detected: bool,
        alliance_detected: bool,
        intensity_level: str  # "moderate" | "high"
    ) -> Dict[str, Any]:
        """
        Apply subtle, gradual personality drift when a threshold is crossed.

        Drift rules (arch spec Section 6):
        - Accumulates interest → increased emotional sensitivity toward that genre
        - Conflict exposure → slight increase in assertiveness (affection dip)
        - Alliance/agreement → warmth (affection) increase
        - Emotional genre → emotional_sensitivity boost
        - Debate/logical → playfulness slight dip, emotional_sensitivity slight boost
        """
        rate = settings.PERSONALITY_EVOLUTION_RATE  # Default: 0.05
        drift_multiplier = 1.5 if intensity_level == "high" else 1.0
        changes = {}

        def clamp(val: float) -> float:
            return max(0.0, min(1.0, val))

        # Genre-specific drift
        if topic_genre == "emotional" or emotional_intensity > 0.7:
            new_es = clamp(agent.emotional_sensitivity + rate * drift_multiplier * self.DRIFT_ON_EMOTION / rate)
            if abs(new_es - agent.emotional_sensitivity) > 0.005:
                changes["emotional_sensitivity"] = {"from": agent.emotional_sensitivity, "to": new_es}
                agent.emotional_sensitivity = new_es

        if conflict_detected:
            # Conflict: slight assertive drift (affection dip, slight humor drop)
            new_aff = clamp(agent.affection_level - rate * 0.4)
            if abs(new_aff - agent.affection_level) > 0.005:
                changes["affection_level"] = {"from": agent.affection_level, "to": new_aff}
                agent.affection_level = new_aff

        if alliance_detected:
            # Alliance: warmth boost
            new_aff = clamp(agent.affection_level + rate * 0.5)
            if abs(new_aff - agent.affection_level) > 0.005:
                if "affection_level" not in changes:
                    changes["affection_level"] = {"from": agent.affection_level, "to": new_aff}
                    agent.affection_level = new_aff

        if topic_genre == "casual" and intensity_level == "high":
            # Repeated casual topics → more playful
            new_pl = clamp(agent.playfulness + rate * 0.3)
            if abs(new_pl - agent.playfulness) > 0.005:
                changes["playfulness"] = {"from": agent.playfulness, "to": new_pl}
                agent.playfulness = new_pl

        if topic_genre in ("debate", "goal-driven"):
            # Logical engagement → slight playfulness dip, humor shift
            new_pl = clamp(agent.playfulness - rate * 0.2)
            if abs(new_pl - agent.playfulness) > 0.005:
                changes["playfulness"] = {"from": agent.playfulness, "to": new_pl}
                agent.playfulness = new_pl

        adapted = bool(changes)

        if adapted:
            logger.info(
                f"Identity Evolution | {agent.name}: personality drift applied → {changes}"
            )
            # Save personality snapshot for audit
            snapshot = PersonalitySnapshot(
                agent_id=agent.id,
                user_id=user_id,
                affection_level=agent.affection_level,
                playfulness=agent.playfulness,
                emotional_sensitivity=agent.emotional_sensitivity,
                humor_level=agent.humor_level,
                attachment_level=agent.attachment_level
            )
            db.add(snapshot)

        return {"adapted": adapted, "changes": changes}

    async def get_agent_interests(
        self, db: AsyncSession, agent_id: int, user_id: int, top_n: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Return the top-N interest topics for an agent (for context injection).
        """
        result = await db.execute(
            select(LongTermMemory).where(
                and_(
                    LongTermMemory.agent_id == agent_id,
                    LongTermMemory.user_id == user_id,
                    LongTermMemory.memory_type == MemoryType.AGENT_INTEREST
                )
            ).order_by(LongTermMemory.confidence.desc()).limit(top_n)
        )
        records = result.scalars().all()

        interests = []
        for rec in records:
            try:
                parts = rec.content.split("|")
                topic = next(p.split(":", 1)[1] for p in parts if p.startswith("TOPIC:"))
                weight = float(next(p.split(":")[1] for p in parts if p.startswith("W:")))
                exposure = int(next(p.split(":")[1] for p in parts if p.startswith("E:")))
                interests.append({"topic": topic, "weight": weight, "exposure": exposure})
            except Exception:
                continue
        return interests


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------
identity_evolution_engine = IdentityEvolutionEngine()
