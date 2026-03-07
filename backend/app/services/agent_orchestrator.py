from typing import List, Dict, Optional, Tuple
import openai
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.chat import Chat, ChatType
from app.models.chat_message import ChatMessage
from app.models.chat_participant import ChatParticipant
from app.models.agent import Agent
from app.services.context_builder import build_context
from app.services.response_generator import generate_agent_response
from app.services.context_service import ContextService
from app.services.enhanced_websocket_manager import enhanced_manager
from app.services.presence_manager import presence_manager
from app.services.identity_evolution import identity_evolution_engine
from app.core.config import settings
from app.core.logging import get_logger
from datetime import datetime
import random
import asyncio

logger = get_logger(__name__)


class AgentOrchestrator:
    async def handle_user_message(
        self,
        db: AsyncSession,
        chat_id: int,
        triggering_message_id: int
    ):

        logger.info(
            f"[Orchestrator] User message received — chat={chat_id}, "
            f"trigger={triggering_message_id} | Human Priority Rule active"
        )

        try:
            chat = await self._load_chat(db, chat_id)
            if not chat:
                logger.error(f"Chat {chat_id} not found")
                return

            await presence_manager.ensure_agents_online(chat_id, db)
            chat = await self._load_chat(db, chat_id)

            # Loading Short-Term Memory 
            msg_result = await db.execute(
                select(ChatMessage)
                .where(ChatMessage.chat_id == chat_id)
                .order_by(ChatMessage.created_at.desc())
                .limit(settings.SHORT_TERM_MEMORY_LIMIT)
            )
            recent_messages: List[ChatMessage] = msg_result.scalars().all()[::-1]

            context_service = ContextService(db)
            await context_service.update_shared_group_context(chat, recent_messages)

            # Trigger Long-Term Memory Update (background)

            from app.db.session import AsyncSessionLocal
            trigger_msg_res = await db.execute(
                select(ChatMessage).where(ChatMessage.id == triggering_message_id)
            )
            trigger_msg = trigger_msg_res.scalar_one_or_none()
            if trigger_msg and trigger_msg.content and len(trigger_msg.content) > 100:
                async def run_memory_update(u_id, a_id, content):
                    async with AsyncSessionLocal() as bg_db:
                        bg_ctx = ContextService(bg_db)
                        await bg_ctx.trigger_long_term_memory_update(u_id, a_id, content)
                        await bg_db.commit()
                if chat.participants:
                    asyncio.create_task(run_memory_update(
                        u_id=chat.user_id,
                        a_id=chat.participants[0].agent_id,
                        content=trigger_msg.content
                    ))

            # Identify online participants
            all_participants = chat.participants
            all_agents = [p.agent for p in all_participants]
            online_participants = [p for p in all_participants if p.agent.is_online]

            if not online_participants:
                logger.info("No online agents. Shared context updated — done.")
                await db.commit()
                return


            current_trigger_msg = trigger_msg
            consecutive_agent_turns = 0

            while consecutive_agent_turns < settings.MAX_CONSECUTIVE_AGENT_MESSAGES:
                agents_to_respond, eligible_count = await self._determine_responders(
                    chat=chat,
                    online_participants=online_participants,
                    recent_messages=recent_messages,
                    triggering_message=current_trigger_msg,
                    turn_index=consecutive_agent_turns
                )
                if not agents_to_respond:
                    logger.info(f"[Orchestrator] Chain complete — no further responders after turn {consecutive_agent_turns}")
                    break

                participant, agent = agents_to_respond[0]

                try:
                    delay = random.uniform(
                        settings.GROUP_TURN_DELAY_MIN,
                        settings.GROUP_TURN_DELAY_MAX
                    )
                    logger.info(f"[Orchestrator] {agent.name} will respond in {delay:.1f}s")
                    await asyncio.sleep(delay)

                    await context_service.update_agent_medium_term_context(
                        participant, recent_messages
                    )

                    # Fetch Agent Interests
                    from app.services.identity_evolution import identity_evolution_engine
                    agent_interests = await identity_evolution_engine.get_agent_interests(
                        db=db,
                        agent_id=agent.id,
                        user_id=chat.user_id
                    )

                    # Build Collective Context for this agent
                    collective_ctx_str = await context_service.generate_collective_context(
                        chat=chat,
                        recent_messages=recent_messages,
                        agent=agent,
                        user_id=chat.user_id,
                        agent_interests=agent_interests
                    )

                    # Get the existing Long-Term Context
                    long_term_context = await context_service.get_long_term_context(
                        user_id=chat.user_id,
                        agent_id=agent.id
                    )

                    # Assemble Full Context Prompt
                    prompt_messages = recent_messages[-settings.PROMPT_HISTORY_LIMIT:]
                    user_display_name = (
                        chat.user.email.split('@')[0]
                        if chat.user and chat.user.email
                        else "User"
                    )
                    context = await build_context(
                        db=db,
                        agent=agent,
                        user=chat.user,
                        recent_messages=prompt_messages,
                        is_group=(chat.chat_type == ChatType.GROUP),
                        long_term_context=long_term_context,
                        medium_term_context=participant.context_state,
                        shared_group_context=chat.context_state,
                        other_agents=[a for a in all_agents if a.id != agent.id],
                        forced_hook=False,
                        collective_context=collective_ctx_str
                    )

                    # Generate Response by injecting the assembled final context
                    response_text = await generate_agent_response(
                        context,
                        agent,
                        user_name=user_display_name,
                        forced_hook=False
                    )

                    if not response_text:
                        break

                    # Determine if termination state is reached and force engagement hook
                    from app.services.response_generator import response_generator

                    projection_msg = ChatMessage(
                        content=response_text,
                        sender_agent_id=agent.id
                    )
                    _, next_eligible_count = await self._determine_responders(
                        chat=chat,
                        online_participants=online_participants,
                        recent_messages=recent_messages + [projection_msg],
                        triggering_message=projection_msg,
                        turn_index=consecutive_agent_turns + 1
                    )

                    is_truly_terminal = (
                        (consecutive_agent_turns + 1 >= settings.MAX_CONSECUTIVE_AGENT_MESSAGES)
                        or (next_eligible_count == 0)
                        or (chat.chat_type == ChatType.PERSONAL)
                    )

                    if is_truly_terminal:
                        if chat.chat_type == ChatType.GROUP:
                            logger.info(
                                f"[Orchestrator] Terminal state — turn={consecutive_agent_turns + 1}, "
                                f"next_eligible={next_eligible_count}. Adding engagement hook."
                            )
                            response_text = await response_generator.force_engagement_hook(
                                response_text, context, agent, user_display_name, is_group=True
                            )

                    # Save & Broadcast the message via the webhook
                    ai_msg = ChatMessage(
                        chat_id=chat_id,
                        sender_agent_id=agent.id,
                        content=response_text,
                        created_at=datetime.utcnow()
                    )
                    db.add(ai_msg)
                    await db.flush()

                    chat.last_message_at = ai_msg.created_at
                    await enhanced_manager.broadcast_to_chat(
                        {"type": "message", "data": ai_msg.to_dict()},
                        chat_id
                    )

                    # Private chat engagement hook
                    if is_truly_terminal and chat.chat_type == ChatType.PERSONAL:
                        if "?" not in response_text:
                            await asyncio.sleep(random.uniform(1.0, 3.0))
                            combined_context = context + [{"role": "assistant", "content": response_text}]
                            hook = await response_generator.generate_engagement_hook(
                                combined_context, agent, user_display_name, is_group=False
                            )
                            if hook:
                                hook_msg = ChatMessage(
                                    chat_id=chat_id,
                                    sender_agent_id=agent.id,
                                    content=hook,
                                    created_at=datetime.utcnow()
                                )
                                db.add(hook_msg)
                                await db.flush()
                                await enhanced_manager.broadcast_to_chat(
                                    {"type": "message", "data": hook_msg.to_dict()},
                                    chat_id
                                )

                    # Identity Evolution
                    await self._trigger_identity_evolution(
                        db=db,
                        agent=agent,
                        user_id=chat.user_id,
                        shared_context=chat.context_state,
                        recent_messages=recent_messages
                    )

                    # Advance loop
                    recent_messages.append(ai_msg)
                    current_trigger_msg = ai_msg
                    consecutive_agent_turns += 1
                    logger.info(
                        f"[Orchestrator] Turn {consecutive_agent_turns} complete — "
                        f"agent={agent.name}, chat={chat_id}"
                    )

                except openai.RateLimitError:
                    logger.warning(f"Rate limit hit during {agent.name}'s turn. Ending chain.")
                    break
                except Exception as e:
                    logger.error(
                        f"Error in turn {consecutive_agent_turns} for {agent.name}: {e}",
                        exc_info=True
                    )
                    break
            await db.commit()

        except Exception as e:
            logger.error(f"[Orchestrator] Global error: {e}", exc_info=True)
            await db.rollback()

    # -------------------------------------------------------------------
    # Silence Handling Logic
    # -------------------------------------------------------------------

    async def handle_silence(
        self,
        db: AsyncSession,
        chat_id: int
    ):
        logger.info(f"[Orchestrator] Evaluating silence for chat {chat_id}")

        try:
            chat = await self._load_chat(db, chat_id)
            if not chat or chat.chat_type != ChatType.GROUP:
                return

            context_service = ContextService(db)

            # Compute topic momentum from shared STM
            momentum = context_service.compute_topic_momentum(chat.context_state)
            logger.info(f"[Orchestrator] Topic momentum for chat {chat_id}: {momentum:.2f}")
            
            SILENCE_MOMENTUM_THRESHOLD = 0.35
            if momentum < SILENCE_MOMENTUM_THRESHOLD:
                logger.info("[Orchestrator] Momentum too low — staying silent.")
                return

            # Probabilistic gate (momentum scales probability)
            if random.random() > momentum:
                logger.info("[Orchestrator] Probabilistic silence gate — no initiation.")
                return

            # Load recent messages
            msg_result = await db.execute(
                select(ChatMessage)
                .where(ChatMessage.chat_id == chat_id)
                .order_by(ChatMessage.created_at.desc())
                .limit(settings.SHORT_TERM_MEMORY_LIMIT)
            )
            recent_messages: List[ChatMessage] = msg_result.scalars().all()[::-1]

            online_participants = [p for p in chat.participants if p.agent.is_online]
            if not online_participants:
                return

            # Last message identity check
            last_msg = recent_messages[-1] if recent_messages else None
            if last_msg and last_msg.sender_agent_id:
                # Don't let an agent talk to itself during silence
                online_participants = [
                    p for p in online_participants
                    if p.agent_id != last_msg.sender_agent_id
                ]
            if not online_participants:
                return

            # Select agent with highest interest alignment to current topic
            best_participant = await self._select_silence_initiator(
                participants=online_participants,
                shared_context=chat.context_state,
                db=db,
                user_id=chat.user_id
            )
            if not best_participant:
                return

            agent = best_participant.agent
            logger.info(
                f"[Orchestrator] Silence initiation — {agent.name} will re-engage "
                f"(momentum={momentum:.2f})"
            )
           
            await asyncio.sleep(random.uniform(8.0, 20.0))

            # Build minimal context for silence initiation
            long_term_context = await context_service.get_long_term_context(
                user_id=chat.user_id, agent_id=agent.id
            )
            agent_interests = await identity_evolution_engine.get_agent_interests(
                db=db, agent_id=agent.id, user_id=chat.user_id
            )
            collective_ctx_str = await context_service.generate_collective_context(
                chat=chat,
                recent_messages=recent_messages,
                agent=agent,
                user_id=chat.user_id,
                agent_interests=agent_interests
            )
            all_agents = [p.agent for p in chat.participants]
            context = await build_context(
                db=db,
                agent=agent,
                user=chat.user,
                recent_messages=recent_messages[-settings.PROMPT_HISTORY_LIMIT:],
                is_group=True,
                long_term_context=long_term_context,
                medium_term_context=best_participant.context_state,
                shared_group_context=chat.context_state,
                other_agents=[a for a in all_agents if a.id != agent.id],
                forced_hook=True,
                collective_context=collective_ctx_str
            )

            user_display_name = (
                chat.user.email.split('@')[0]
                if chat.user and chat.user.email else "User"
            )
            response_text = await generate_agent_response(
                context, agent, user_name=user_display_name
            )
            if not response_text:
                return

            async with __import__('app.db.session', fromlist=['AsyncSessionLocal']).AsyncSessionLocal() as save_db:
                ai_msg = ChatMessage(
                    chat_id=chat_id,
                    sender_agent_id=agent.id,
                    content=response_text,
                    created_at=datetime.utcnow()
                )
                save_db.add(ai_msg)
                await save_db.flush()

                # Update chat timestamp
                chat_row = await save_db.get(Chat, chat_id)
                if chat_row:
                    chat_row.last_message_at = ai_msg.created_at

                await save_db.commit()
                await enhanced_manager.broadcast_to_chat(
                    {"type": "message", "data": ai_msg.to_dict()},
                    chat_id
                )
                logger.info(f"[Orchestrator] Silence broken by {agent.name} in chat {chat_id}")

        except Exception as e:
            logger.error(f"[Orchestrator] Silence handler error: {e}", exc_info=True)

    async def _select_silence_initiator(
        self,
        participants: List[ChatParticipant],
        shared_context: Optional[Dict],
        db: AsyncSession,
        user_id: int
    ) -> Optional[ChatParticipant]:
    
        if not shared_context:
            return random.choice(participants) if participants else None

        current_topic = shared_context.get("current_topic", "")
        best_score = -1.0
        best_participant = None

        for p in participants:
            score = 0.0

            # Check interest alignment
            interests = await identity_evolution_engine.get_agent_interests(
                db=db, agent_id=p.agent_id, user_id=user_id
            )
            for interest in interests:
                if current_topic and interest.get("topic", "").lower() in current_topic.lower():
                    score += interest.get("weight", 0)
                    break

            # Fallback: agents that contributed to active topics speak first
            active_topics = shared_context.get("active_topics", [])
            for t in active_topics:
                if isinstance(t, dict) and p.agent.name in t.get("contributors", []):
                    score += 0.3
                    break

            # Unresolved items boost initiative
            if p.context_state and p.context_state.get("unresolved_for_me"):
                score += 0.2

            if score > best_score:
                best_score = score
                best_participant = p

        return best_participant or (random.choice(participants) if participants else None)

    # -------------------------------------------------------------------
    # SPEAKER SELECTION 
    # -------------------------------------------------------------------

    async def _determine_responders(
        self,
        chat: Chat,
        online_participants: List[ChatParticipant],
        recent_messages: List[ChatMessage],
        triggering_message: Optional[ChatMessage],
        turn_index: int = 0
    ) -> Tuple[List[Tuple[ChatParticipant, Agent]], int]:


        if chat.chat_type == ChatType.PERSONAL:
            if triggering_message and triggering_message.sender_user_id:
                return [(online_participants[0], online_participants[0].agent)], 1
            return [], 0

        # Group chat responder Logic
        eligibility_list = []

        consecutive_agents = 0
        for m in reversed(recent_messages):
            if m.sender_agent_id:
                consecutive_agents += 1
            else:
                break

        last_speaker_agent_id = (
            recent_messages[-1].sender_agent_id if recent_messages else None
        )
        for participant in online_participants:
            agent = participant.agent

            # Priority Rule : direct mention initiates a response even if consecutive agent reached limit
            is_directly_addressed = (
                triggering_message
                and triggering_message.content
                and agent.name.lower() in triggering_message.content.lower()
            )

            if (not is_directly_addressed
                    and consecutive_agents >= settings.MAX_CONSECUTIVE_AGENT_MESSAGES
                    and triggering_message
                    and triggering_message.sender_agent_id):
                continue

            # No agent speaks twice in a row or more than 3 times in a recent message array
            if agent.id == last_speaker_agent_id:
                continue
            if not is_directly_addressed:
                recent_by_agent = [
                    m for m in recent_messages[-6:]
                    if m.sender_agent_id == agent.id
                ]
                if len(recent_by_agent) >= 3:
                    continue

            score = await self._calculate_speak_score(
                agent=agent,
                triggering_message=triggering_message,
                chat_context=chat.context_state,
                participant_context=participant.context_state,
                recent_messages=recent_messages,
                turn_index=turn_index
            )

            eligibility_list.append((score, participant, agent))

        # Sort by score descending
        eligibility_list.sort(key=lambda x: x[0], reverse=True)

        for score, p, a in eligibility_list:
            logger.info(
                f"[SpeakScore] chat={chat.id} agent={a.name} score={score:.3f}"
            )

        # Determine max responders
        group_indicators = ["everyone", "guys", "all", "team", "you both", "you all"]
        is_group_directed = (
            triggering_message
            and any(
                word in triggering_message.content.lower()
                for word in group_indicators
            )
        )
        max_responders = 2 if is_group_directed else 1

        responders = []
        eligible_count = 0
        for score, p, a in eligibility_list:
            if score >= 0.4:
                eligible_count += 1
                if len(responders) < max_responders:
                    responders.append((p, a))

        # always ensure response to user or direct mention
        if triggering_message and not responders and eligibility_list:
            is_name_mentioned = any(
                a.name.lower() in triggering_message.content.lower()
                for _, _, a in eligibility_list
            )
            if is_name_mentioned or triggering_message.sender_user_id:
                best_score, best_p, best_a = eligibility_list[0]
                logger.info(
                    f"[Orchestrator] Failsafe — {best_a.name} responding to "
                    f"{'direct mention' if is_name_mentioned else 'user message'}"
                )
                responders.append((best_p, best_a))
                eligible_count = max(eligible_count, 1)

        return responders, eligible_count

    # -------------------------------------------------------------------
    # SPEAK SCORE CALCULATION
    # -------------------------------------------------------------------

    async def _calculate_speak_score(
        self,
        agent: Agent,
        triggering_message: Optional[ChatMessage],
        chat_context: Optional[Dict],
        participant_context: Optional[Dict],
        recent_messages: List[ChatMessage],
        turn_index: int = 0
    ) -> float:

        score = 0.2  # Base baseline
        if not triggering_message or not triggering_message.content:
            return score

        content_lower = triggering_message.content.lower()

        is_direct_address = agent.name.lower() in content_lower
        is_human_message = bool(triggering_message.sender_user_id)
        is_question = content_lower.endswith('?') or '?' in content_lower


        if is_human_message:
            score += 0.15

        group_indicators = ["everyone", "guys", "all", "team", "you all"]
        if any(w in content_lower for w in group_indicators):
            score += 0.1

        if is_direct_address:
            score += 0.6

        if is_question and is_direct_address:
            score += 0.3

        # ── 4. Base message weight (attention) ????
        score += 0.2

        # ── 5. Unresolved items boost ????
        if participant_context and participant_context.get("unresolved_for_me"):
            score += 0.1

        # Topic relevance (agent interest signals)
        if participant_context and "interest_signals" in participant_context:
            interest_signals = participant_context["interest_signals"]
            if isinstance(interest_signals, dict) and chat_context:
                current_topic = chat_context.get("current_topic", "")
                for topic_key, topic_score in interest_signals.items():
                    if current_topic and topic_key.lower() in current_topic.lower():
                        score += min(0.15, float(topic_score) * 0.15)
                        break

        # Genre X personality fit check
        if chat_context:
            genre = chat_context.get("topic_genre", "casual")
            if genre == "emotional" and agent.emotional_sensitivity > 0.7:
                score += 0.08
            elif genre in ("casual", "random") and agent.playfulness > 0.7:
                score += 0.06
            elif genre == "debate" and agent.affection_level < 0.4:
                score += 0.05
            elif genre == "goal-driven" and hasattr(agent, 'group_personality_type'):
                from app.models.agent import GroupPersonalityType
                if agent.group_personality_type in (
                    GroupPersonalityType.LEADER, GroupPersonalityType.LOGICAL
                ):
                    score += 0.07

        if chat_context and "active_topics" in chat_context:
            for topic in chat_context["active_topics"]:
                if isinstance(topic, dict) and agent.name in topic.get("contributors", []):
                    score += 0.1
                    break

        if not any(m.sender_agent_id == agent.id for m in recent_messages[-4:]):
            score += 0.05

        if turn_index > 0 and not is_direct_address:
            score -= (turn_index * 0.05)

        if is_direct_address and is_question:
            score = max(score, 0.7)

        return max(0.0, min(score, 1.0))

    # -------------------------------------------------------------------
    # IDENTITY EVOLUTION TRIGGER
    # -------------------------------------------------------------------

    async def _trigger_identity_evolution(
        self,
        db: AsyncSession,
        agent: Agent,
        user_id: int,
        shared_context: Optional[Dict],
        recent_messages: List[ChatMessage]
    ):
        if not shared_context:
            return
        try:
            topic = shared_context.get("current_topic", "")
            topic_genre = shared_context.get("topic_genre", "casual")
            topic_continuing = shared_context.get("topic_continuing", True)
            major_events = shared_context.get("major_events", [])
            group_tone = shared_context.get("group_tone", "neutral")

            if not topic:
                return

            high_emotion_words = ["angry", "excited", "upset", "thrilled", "conflict", "heated"]
            emotional_intensity = 0.3
            if any(w in group_tone.lower() for w in high_emotion_words):
                emotional_intensity = 0.75

            conflict_keywords = ["conflict", "disagreement", "argument", "debate", "clash"]
            alliance_keywords = ["agree", "support", "alliance", "consensus", "together"]

            events_str = " ".join(str(e) for e in major_events).lower()
            conflict_detected = any(k in events_str for k in conflict_keywords)
            alliance_detected = any(k in events_str for k in alliance_keywords)

            report = await identity_evolution_engine.process_turn(
                db=db,
                agent=agent,
                user_id=user_id,
                topic=topic,
                topic_genre=topic_genre,
                emotional_intensity=emotional_intensity,
                conflict_detected=conflict_detected,
                alliance_detected=alliance_detected,
                topic_is_repeat=topic_continuing  # continuing = repeat
            )

            if report.get("personality_adapted"):
                logger.info(
                    f"[IdentityEvolution] {agent.name} adapted: "
                    f"{report.get('changes', {})}"
                )

        except Exception as e:
            logger.error(f"[IdentityEvolution] Error for {agent.name}: {e}")


    async def _load_chat(self, db: AsyncSession, chat_id: int) -> Optional[Chat]:
        result = await db.execute(
            select(Chat)
            .where(Chat.id == chat_id)
            .options(
                selectinload(Chat.participants).selectinload(ChatParticipant.agent),
                selectinload(Chat.user)
            )
        )
        return result.scalar_one_or_none()


agent_orchestrator = AgentOrchestrator()
