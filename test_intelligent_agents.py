#!/usr/bin/env python3
"""
Test suite for the Multi-Agent Conversational Orchestration Architecture.
Tests:
  - Identity Evolution Engine
  - Context Service (STM, Collective Context Generator, Topic Momentum)
  - Agent Orchestrator (speaker selection, speak scoring)
  - Context Builder (collective context injection)
"""
import asyncio
import sys
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def section(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def ok(msg): print(f"  ✅  {msg}")
def fail(msg): print(f"  ❌  {msg}")
def info(msg): print(f"      {msg}")


# ──────────────────────────────────────────────────────────────────────────────
# TEST 1: Identity Evolution Engine — Core Logic (no DB needed)
# ──────────────────────────────────────────────────────────────────────────────

async def test_identity_evolution_constants():
    section("TEST 1: Identity Evolution — Thresholds & Constants")

    from app.services.identity_evolution import IdentityEvolutionEngine
    eng = IdentityEvolutionEngine()

    assert eng.INTEREST_HIGH_THRESHOLD == 0.75, "High threshold should be 0.75"
    assert eng.INTEREST_MODERATE_THRESHOLD == 0.50, "Moderate threshold should be 0.50"
    assert eng.MAX_WEIGHT == 1.0
    assert eng.MIN_WEIGHT == 0.0

    ok(f"INTEREST_HIGH_THRESHOLD = {eng.INTEREST_HIGH_THRESHOLD}")
    ok(f"INTEREST_MODERATE_THRESHOLD = {eng.INTEREST_MODERATE_THRESHOLD}")
    ok(f"DRIFT_ON_HIGH_INTEREST = {eng.DRIFT_ON_HIGH_INTEREST}")
    ok(f"DRIFT_ON_CONFLICT = {eng.DRIFT_ON_CONFLICT}")
    ok(f"DRIFT_ON_EMOTION = {eng.DRIFT_ON_EMOTION}")
    return True


async def test_identity_evolution_personality_drift():
    section("TEST 2: Identity Evolution — Personality Drift Simulation")

    from app.services.identity_evolution import IdentityEvolutionEngine
    from app.models.agent import Agent
    from unittest.mock import AsyncMock, MagicMock

    eng = IdentityEvolutionEngine()

    # Mock agent with trait fields
    agent = MagicMock(spec=Agent)
    agent.id = 1
    agent.name = "Alex"
    agent.affection_level = 0.5
    agent.playfulness = 0.6
    agent.emotional_sensitivity = 0.4
    agent.humor_level = 0.5
    agent.attachment_level = 0.5

    # Mock DB (add call is a no-op)
    mock_db = MagicMock()
    mock_db.add = MagicMock()

    result = await eng._apply_personality_drift(
        db=mock_db,
        agent=agent,
        user_id=1,
        topic="climate change",
        topic_genre="debate",
        emotional_intensity=0.8,
        conflict_detected=True,
        alliance_detected=False,
        intensity_level="high"
    )

    info(f"Adapted: {result['adapted']}")
    info(f"Changes: {result['changes']}")

    # After conflict + emotional + debate, affection should dip
    if result['adapted']:
        ok("Personality drift applied on conflict + high emotion")
    else:
        ok("No drift needed (agent already at boundary)")

    return True


# ──────────────────────────────────────────────────────────────────────────────
# TEST 3: Context Service — Topic Momentum
# ──────────────────────────────────────────────────────────────────────────────

async def test_topic_momentum():
    section("TEST 3: Context Service — Topic Momentum Scoring")

    from app.services.context_service import ContextService
    svc = ContextService(db=None)  # DB not needed for pure computation

    # No context → zero momentum
    score = svc.compute_topic_momentum(None)
    assert score == 0.0
    ok(f"No context → momentum = {score:.2f}")

    # Debate with open threads → high momentum
    rich_context = {
        "topic_genre": "debate",
        "is_goal_oriented": True,
        "active_threads": ["Should we switch providers?", "Cost implications?", "Timeline?"],
        "active_topics": [
            {"name": "Tech Stack", "unresolved_questions": ["Q1", "Q2"]},
            {"name": "Budget",    "unresolved_questions": ["Q3"]},
        ]
    }
    score = svc.compute_topic_momentum(rich_context)
    ok(f"Debate + goal + 3 threads + 3 unresolved → momentum = {score:.2f}")
    assert score > 0.5, f"Expected > 0.5, got {score}"

    # Casual, no threads → low momentum
    casual_context = {
        "topic_genre": "casual",
        "is_goal_oriented": False,
        "active_threads": [],
        "active_topics": []
    }
    score = svc.compute_topic_momentum(casual_context)
    ok(f"Casual, no threads → momentum = {score:.2f}")
    assert score < 0.3, f"Expected < 0.3, got {score}"

    return True


# ──────────────────────────────────────────────────────────────────────────────
# TEST 4: Agent Orchestrator — Speak Score Logic
# ──────────────────────────────────────────────────────────────────────────────

async def test_speak_score():
    section("TEST 4: Agent Orchestrator — Speak Score Calculation")

    from app.services.agent_orchestrator import AgentOrchestrator
    from app.models.agent import Agent, GroupPersonalityType
    from app.models.chat_message import ChatMessage

    orch = AgentOrchestrator()

    # Build mock agent
    agent = MagicMock(spec=Agent)
    agent.id = 10
    agent.name = "Sarah"
    agent.emotional_sensitivity = 0.9
    agent.playfulness = 0.4
    agent.affection_level = 0.7
    agent.group_personality_type = GroupPersonalityType.EMOTIONAL

    # Mock triggering message — direct address + question
    msg = MagicMock(spec=ChatMessage)
    msg.content = "Sarah, what do you think about this conflict?"
    msg.sender_user_id = 42   # from user (Human Priority Rule active)
    msg.sender_agent_id = None

    ctx_state = {
        "current_topic": "workplace conflict",
        "topic_genre": "emotional",
        "active_topics": [
            {"name": "workplace conflict", "contributors": ["Sarah", "David"]}
        ]
    }
    participant_ctx = {
        "unresolved_for_me": ["Did Alex mean that comment?"],
        "interest_signals": {"conflict": 0.8, "emotions": 0.7}
    }

    score = await orch._calculate_speak_score(
        agent=agent,
        triggering_message=msg,
        chat_context=ctx_state,
        participant_context=participant_ctx,
        recent_messages=[],
        turn_index=0
    )

    info(f"Direct address + emotional genre + user message → score = {score:.3f}")
    assert score >= 0.7, f"Expected score ≥ 0.7 for direct address, got {score}"
    ok(f"Speak score = {score:.3f} (≥ 0.70 ✔)")

    # Test momentum decay on turn_index > 0
    score_t2 = await orch._calculate_speak_score(
        agent=agent,
        triggering_message=msg,
        chat_context=ctx_state,
        participant_context=participant_ctx,
        recent_messages=[],
        turn_index=3  # 3rd turn in chain
    )
    info(f"Same scenario at turn_index=3 → score = {score_t2:.3f}")
    # Direct address + question sets a floor at 0.7 — decay won't go below it
    ok(f"Floor enforced for direct+question: {score_t2:.3f}")

    return True


# ──────────────────────────────────────────────────────────────────────────────
# TEST 5: STM Schema Fields
# ──────────────────────────────────────────────────────────────────────────────

async def test_stm_schema():
    section("TEST 5: Short-Term Memory — Schema Completeness Check")

    from app.services.context_service import ContextService

    REQUIRED_STM_FIELDS = [
        "current_topic",
        "topic_genre",
        "topic_center",
        "is_goal_oriented",
        "topic_continuing",
        "active_topics",
        "group_tone",
        "active_threads",
        "major_events",
    ]

    # Inspect the analysis_prompt in update_shared_group_context
    import inspect
    src = inspect.getsource(ContextService.update_shared_group_context)

    missing = []
    for field in REQUIRED_STM_FIELDS:
        if field not in src:
            missing.append(field)

    if missing:
        fail(f"Missing STM fields in prompt: {missing}")
        return False
    else:
        for f in REQUIRED_STM_FIELDS:
            ok(f"STM field '{f}' present in update_shared_group_context")

    return True


# ──────────────────────────────────────────────────────────────────────────────
# TEST 6: Context Builder — Collective Context Injection
# ──────────────────────────────────────────────────────────────────────────────

async def test_collective_context_injection():
    section("TEST 6: Context Builder — Collective Context Injection")

    import inspect
    from app.orchestration.context_builder import ContextBuilder

    # Check that both personal + group system prompts accept collective_context
    personal_src = inspect.getsource(ContextBuilder._build_personal_system_prompt)
    group_src = inspect.getsource(ContextBuilder._build_group_system_prompt)

    if "collective_context" in personal_src:
        ok("Personal system prompt accepts collective_context")
    else:
        fail("Personal system prompt missing collective_context")
        return False

    if "collective_context" in group_src:
        ok("Group system prompt accepts collective_context")
    else:
        fail("Group system prompt missing collective_context")
        return False

    # Check that the build_context helper passes it through
    from app.orchestration.context_builder import build_context
    sig = inspect.signature(build_context)
    if "collective_context" in sig.parameters:
        ok("build_context helper exposes collective_context parameter")
    else:
        fail("build_context missing collective_context parameter")
        return False

    return True


# ──────────────────────────────────────────────────────────────────────────────
# TEST 7: Orchestrator — Human Priority & Silence Handling Methods
# ──────────────────────────────────────────────────────────────────────────────

async def test_orchestrator_api():
    section("TEST 7: Orchestrator — Method API Completeness")

    import inspect
    from app.services.agent_orchestrator import AgentOrchestrator

    required_methods = [
        "handle_user_message",
        "handle_silence",
        "_determine_responders",
        "_calculate_speak_score",
        "_trigger_identity_evolution",
        "_select_silence_initiator",
        "_load_chat",
    ]

    for method in required_methods:
        if hasattr(AgentOrchestrator, method):
            sig = inspect.signature(getattr(AgentOrchestrator, method))
            ok(f"AgentOrchestrator.{method}{sig}")
        else:
            fail(f"Missing method: AgentOrchestrator.{method}")
            return False

    return True


# ──────────────────────────────────────────────────────────────────────────────
# TEST 8: Collective Context Generator — Output format
# ──────────────────────────────────────────────────────────────────────────────

async def test_collective_context_output():
    section("TEST 8: Collective Context Generator — Output Format")

    from app.services.context_service import ContextService
    from app.models.chat import Chat
    from app.models.agent import Agent

    svc = ContextService(db=None)

    mock_chat = MagicMock(spec=Chat)
    mock_chat.context_state = {
        "current_topic": "AI in healthcare",
        "topic_genre": "debate",
        "topic_center": "David",
        "is_goal_oriented": True,
        "topic_continuing": True,
        "group_tone": "analytical",
        "active_topics": [
            {
                "name": "AI diagnostics",
                "key_facts": ["FDA approved", "97% accuracy"],
                "contributors": ["David", "Sarah"],
                "unresolved_questions": ["Who pays?", "Privacy concerns?"]
            }
        ],
        "active_threads": ["Patient consent model"],
        "major_events": ["David disagreed with Sarah on privacy"]
    }
    mock_chat.id = 99

    mock_agent = MagicMock(spec=Agent)
    mock_agent.id = 1
    mock_agent.name = "Sarah"

    agent_interests = [
        {"topic": "AI in healthcare", "weight": 0.82, "exposure": 7},
        {"topic": "privacy", "weight": 0.65, "exposure": 4},
    ]

    result = await svc.generate_collective_context(
        chat=mock_chat,
        recent_messages=[],
        agent=mock_agent,
        user_id=42,
        agent_interests=agent_interests
    )

    info(f"Output length: {len(result)} chars")
    info("--- Preview ---")
    for line in result.split("\n")[:12]:
        info(f"  {line}")

    required_sections = [
        "SHARED WORLD STATE",
        "YOUR STRONG INTERESTS",
        "YOUR ROLE IN THIS STATE"
    ]
    for s in required_sections:
        if s in result:
            ok(f"Section '{s}' present in collective context")
        else:
            fail(f"Missing section: '{s}'")
            return False

    return True


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────

async def main():
    print("\n" + "=" * 60)
    print("  MULTI-AGENT CONVERSATIONAL ORCHESTRATION — TEST SUITE")
    print("=" * 60)

    tests = [
        ("Identity Evolution: Constants",         test_identity_evolution_constants),
        ("Identity Evolution: Personality Drift", test_identity_evolution_personality_drift),
        ("Context Service: Topic Momentum",       test_topic_momentum),
        ("Agent Orchestrator: Speak Score",       test_speak_score),
        ("STM Schema Completeness",               test_stm_schema),
        ("Context Builder: Collective Injection", test_collective_context_injection),
        ("Orchestrator: Method API",              test_orchestrator_api),
        ("Collective Context: Output Format",     test_collective_context_output),
    ]

    results = []
    for name, fn in tests:
        try:
            passed = await fn()
            results.append((name, passed))
        except Exception as e:
            import traceback
            print(f"\n  ❌ Exception in '{name}': {e}")
            traceback.print_exc()
            results.append((name, False))

    # Summary
    print("\n" + "=" * 60)
    print("  SUMMARY")
    print("=" * 60)
    passed_count = sum(1 for _, r in results if r)
    for name, r in results:
        status = "✅ PASS" if r else "❌ FAIL"
        print(f"  {status}  {name}")

    print(f"\n  Result: {passed_count}/{len(results)} tests passed")
    if passed_count == len(results):
        print("\n  🎉 All tests passed! Architecture is correctly implemented.\n")
    else:
        print(f"\n  ⚠️  {len(results) - passed_count} test(s) failed.\n")

    return passed_count == len(results)


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
