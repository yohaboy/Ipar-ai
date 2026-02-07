from typing import List, Dict, Optional
import openai
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.chat import Chat, ChatType
from app.models.chat_message import ChatMessage
from app.models.chat_participant import ChatParticipant
from app.models.agent import Agent
from app.orchestration.context_builder import build_context
from app.orchestration.response_generator import generate_agent_response
from app.services.context_service import ContextService
from app.services.enhanced_websocket_manager import enhanced_manager
from app.services.presence_manager import presence_manager
from app.core.config import settings
from app.core.logging import get_logger
from datetime import datetime
import random
import asyncio

logger = get_logger(__name__)

class AgentOrchestrator:
    """
    Orchestrates the AI response generation flow.
    - Determines which agents should respond
    - Fetches context and memory
    - Generates and saves responses
    - Broadcasts updates via WebSocket
    """
    
    async def handle_user_message(
        self,
        db: AsyncSession,
        chat_id: int,
        triggering_message_id: int
    ):
        """
        Process a user message and generate appropriate agent responses.
        
        Args:
            db: Async database session
            chat_id: The chat room ID
            triggering_message_id: The ID of the message that triggered this flow
        """
        logger.info(f"Orchestrating AI responses for chat {chat_id} (trigger: {triggering_message_id})")
        
        try:
            # Load chat with its owner user (for context names) and participants
            chat_result = await db.execute(
                select(Chat)
                .where(Chat.id == chat_id)
                .options(
                    selectinload(Chat.participants).selectinload(ChatParticipant.agent),
                    selectinload(Chat.user)
                )
            )
            chat = chat_result.scalar_one_or_none()
            if not chat:
                logger.error(f"Chat {chat_id} not found in orchestrator")
                return

            # Ensure agents are online if user is active
            await presence_manager.ensure_agents_online(chat_id, db)
            
            # RE-LOAD participants to ensure we have the latest presence states
            chat_result = await db.execute(
                select(Chat)
                .where(Chat.id == chat_id)
                .options(
                    selectinload(Chat.participants).selectinload(ChatParticipant.agent),
                    selectinload(Chat.user)
                )
            )
            chat = chat_result.scalar_one_or_none()

            # Load recent conversation history (Short-term context: sliding window based on settings)
            msg_result = await db.execute(
                select(ChatMessage)
                .where(ChatMessage.chat_id == chat_id)
                .order_by(ChatMessage.created_at.desc())
                .limit(settings.SHORT_TERM_MEMORY_LIMIT)
            )
            # Reversing to get chronological order [oldest -> newest]
            recent_messages = msg_result.scalars().all()[::-1]

            # Initialize Context Service
            context_service = ContextService(db)

            # Trigger long-term memory update asynchronously (User Memory)
            # We create a separate session for this background task to avoid concurrent conflicts
            from app.db.session import AsyncSessionLocal
            
            async def run_memory_update(u_id, a_id, content):
                async with AsyncSessionLocal() as bg_db:
                    bg_context_service = ContextService(bg_db)
                    await bg_context_service.trigger_long_term_memory_update(
                        user_id=u_id,
                        agent_id=a_id,
                        message_content=content
                    )
                    await bg_db.commit()

            trigger_msg_res = await db.execute(select(ChatMessage).where(ChatMessage.id == triggering_message_id))
            trigger_msg = trigger_msg_res.scalar_one_or_none()
            if trigger_msg and trigger_msg.content and len(trigger_msg.content) > 100:
                asyncio.create_task(run_memory_update(
                    u_id=chat.user_id,
                    a_id=chat.participants[0].agent_id, # Base agent for general user memory
                    content=trigger_msg.content
                ))

            # Identify which agents are online and COULD respond.
            all_participants = chat.participants
            all_agents = [p.agent for p in all_participants]
            online_participants = [p for p in all_participants if p.agent.is_online]
            
            # Update Shared Group Context (Canonical view)
            # This is awaited to ensure all agents have the latest 'topic'
            await context_service.update_shared_group_context(chat, recent_messages)
            
            if not online_participants:
                logger.info("No online agents found to respond. Updating shared context anyway.")
                await db.commit() # Save shared context update
                return

            # CHAIN ORCHESTRATION LOOP
            # This allows agents to react to the *last* thing said (User or AI)
            current_trigger_msg = trigger_msg
            consecutive_agent_turns = 0

            while consecutive_agent_turns < settings.MAX_CONSECUTIVE_AGENT_MESSAGES:
                # 1. Determine who should speak NEXT based on the current trigger (User or AI message)
                # Now returns both the responders list and the total number of interested agents
                agents_to_respond, eligible_count = await self._determine_responders(
                    chat=chat,
                    online_participants=online_participants,
                    recent_messages=recent_messages,
                    triggering_message=current_trigger_msg,
                    turn_index=consecutive_agent_turns
                )

                if not agents_to_respond:
                    logger.info(f"Orchestration complete: No further responders after Turn {consecutive_agent_turns}")
                    break

                # Process the BEST responder for this single turn
                participant, agent = agents_to_respond[0]
                
                try:
                    # NATURAL TIMING DELAY (simulate human typing/thought)
                    # For agent-to-agent interactions, the delay adds realism
                    delay = random.uniform(settings.GROUP_TURN_DELAY_MIN, settings.GROUP_TURN_DELAY_MAX)
                    logger.info(f"Natural delay: sleeping {delay:.2f}s before {agent.name} responds")
                    await asyncio.sleep(delay)

                    # Update agent's personal perception
                    await context_service.update_agent_medium_term_context(participant, recent_messages)

                    # Build context
                    long_term_context = await context_service.get_long_term_context(user_id=chat.user_id, agent_id=agent.id)
                    prompt_messages = recent_messages[-settings.PROMPT_HISTORY_LIMIT:]
                    user_display_name = chat.user.email.split('@')[0] if chat.user.email else "User"

                    context = await build_context(
                        db=db, agent=agent, user=chat.user,
                        recent_messages=prompt_messages,
                        is_group=chat.chat_type == ChatType.GROUP,
                        long_term_context=long_term_context,
                        medium_term_context=participant.context_state,
                        shared_group_context=chat.context_state,
                        other_agents=[a for a in all_agents if a.id != agent.id],
                        forced_hook=False
                    )

                    # 1. Generate core response
                    # We generate WITHOUT the hook prompt first to avoid repetitive "every sentence" hooks
                    response_text = await generate_agent_response(
                         context, 
                         agent, 
                         user_name=user_display_name,
                         forced_hook=False
                    )
                    
                    if not response_text:
                        break

                    # 2. MATHEMATICAL PROJECTION: Is this actually the end of the chain?
                    # We check if ANY other agents will want to respond to what was just generated.
                    from app.orchestration.response_generator import response_generator
                    
                    projection_msg = ChatMessage(content=response_text, sender_agent_id=agent.id)
                    _, next_eligible_count = await self._determine_responders(
                        chat=chat,
                        online_participants=online_participants,
                        recent_messages=recent_messages + [projection_msg],
                        triggering_message=projection_msg,
                        turn_index=consecutive_agent_turns + 1
                    )
                    
                    is_truly_terminal = (
                        (consecutive_agent_turns + 1 >= settings.MAX_CONSECUTIVE_AGENT_MESSAGES) or 
                        (next_eligible_count == 0) or
                        (chat.chat_type == ChatType.PERSONAL)
                    )
                    
                    if is_truly_terminal:
                        if chat.chat_type == ChatType.GROUP:
                            logger.info(f"Terminal State Detected (Projection): turns={consecutive_agent_turns+1}, next_eligible={next_eligible_count}. Appending hook.")
                            response_text = await response_generator.force_engagement_hook(
                                response_text, context, agent, user_display_name,
                                is_group=True
                            )
                        else:
                            # Private Chat: Send first message normally, then decide on a second post for engagement
                            logger.info(f"Private Terminal Turn Detected. Sending first message.")
                    
                    ai_msg = ChatMessage(
                        chat_id=chat_id, sender_agent_id=agent.id,
                        content=response_text, created_at=datetime.utcnow()
                    )
                    db.add(ai_msg)
                    await db.flush()
                    
                    chat.last_message_at = ai_msg.created_at
                    await enhanced_manager.broadcast_to_chat({"type": "message", "data": ai_msg.to_dict()}, chat_id)
                    
                    # 3. PRIVATE CHAT FOLLOW-UP: Send a separate hook if needed
                    if is_truly_terminal and chat.chat_type == ChatType.PERSONAL:
                        # Only follow up if the first message didn't already have a question
                        if "?" not in response_text:
                            # Natural delay between posts
                            await asyncio.sleep(random.uniform(1.0, 3.0))
                            
                            logger.info(f"Generating separate engagement hook for private chat.")
                             # Inject current response into context for analysis
                            combined_context = context + [{"role": "assistant", "content": response_text}]
                            hook = await response_generator.generate_engagement_hook(
                                combined_context, agent, user_display_name, is_group=False
                            )
                            
                            if hook:
                                hook_msg = ChatMessage(
                                    chat_id=chat_id, sender_agent_id=agent.id,
                                    content=hook, created_at=datetime.utcnow()
                                )
                                db.add(hook_msg)
                                await db.flush()
                                await enhanced_manager.broadcast_to_chat({"type": "message", "data": hook_msg.to_dict()}, chat_id)
                                logger.info(f"Sent second-post hook: {hook}")

                    # Update loop state
                    recent_messages.append(ai_msg)
                    current_trigger_msg = ai_msg
                    consecutive_agent_turns += 1
                    logger.info(f"AI Response cycle complete: turn={consecutive_agent_turns}, agent={agent.name}, chat={chat_id}")

                except openai.RateLimitError:
                    logger.warning(f"Rate limit hit during {agent.name}'s turn. Ending chain.")
                    break
                except Exception as e:
                    logger.error(f"Error in turn {consecutive_agent_turns} for {agent.name}: {e}", exc_info=True)
                    break # Stop context chain on error

            # Commit all AI messages and chat updates
            await db.commit()
            
        except Exception as e:
            logger.error(f"Global error in AgentOrchestrator: {e}", exc_info=True)
            await db.rollback()

    async def _determine_responders(
        self,
        chat: Chat,
        online_participants: List[ChatParticipant],
        recent_messages: List[ChatMessage],
        triggering_message: Optional[ChatMessage],
        turn_index: int = 0
    ) -> tuple[List[tuple[ChatParticipant, Agent]], int]:
        """
        Calculates Speak Scores and selects agents based on social dynamics and session history.
        Returns (list of responders, total_eligible_count)
        """
        if chat.chat_type == ChatType.PERSONAL:
            # Speak only if the last message was from the user
            if triggering_message and triggering_message.sender_user_id:
                return [(online_participants[0], online_participants[0].agent)], 1
            return [], 0

        # Group chat logic
        eligibility_list = []
        
        # Anti-Loop Safety
        consecutive_agents = 0
        for m in reversed(recent_messages):
            if m.sender_agent_id: consecutive_agents += 1
            else: break

        # Identity of the last speaker
        last_speaker_agent_id = recent_messages[-1].sender_agent_id if recent_messages else None

        for participant in online_participants:
            agent = participant.agent
            
            # Rule: Direct name mention OVERRIDES anti-loop and momentum suppression
            is_directly_addressed = triggering_message and agent.name.lower() in triggering_message.content.lower()

            # 1. Anti-Loop Check (Exempt if directly addressed)
            if not is_directly_addressed and consecutive_agents >= settings.MAX_CONSECUTIVE_AGENT_MESSAGES and (triggering_message and triggering_message.sender_agent_id):
                continue

            # 2. No agent may speak twice in a row (STRICT)
            if agent.id == last_speaker_agent_id:
                continue

            # 3. No agent may speak more than once every N turns (Exempt if directly addressed)
            if not is_directly_addressed:
                recent_turns_by_agent = [m for m in recent_messages[-6:] if m.sender_agent_id == agent.id]
                if len(recent_turns_by_agent) >= 3:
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
        
        # Log scores for tuning
        for score, p, a in eligibility_list:
            logger.info(f"SpeakScore | chat={chat.id} agent={a.name} score={score:.2f}")
        
        # Pick responders
        # Any message addressing the group allows up to 2 responders
        group_indicators = ["everyone", "guys", "all", "team", "you both", "you all"]
        is_group_directed = triggering_message and any(word in triggering_message.content.lower() for word in group_indicators)
        max_responders = 2 if is_group_directed else 1

        responders = []
        eligible_count = 0
        for score, p, a in eligibility_list:
            if score >= 0.4: # Restored threshold to ensure responsiveness
                eligible_count += 1
                if len(responders) < max_responders:
                    responders.append((p, a))
        
        # Fail-safe: Always ensure a response to direct address or User messages
        if triggering_message and not responders and eligibility_list:
            is_directly_addressed = any(a.name.lower() in triggering_message.content.lower() for _, _, a in eligibility_list)
            if is_directly_addressed or triggering_message.sender_user_id:
                best_score, best_p, best_a = eligibility_list[0]
                logger.info(f"Failsafe triggered: {best_a.name} responding to {'direct mention' if is_directly_addressed else 'user'}")
                responders.append((best_p, best_a))
                eligible_count = max(eligible_count, 1)
                
        return responders, eligible_count

    async def _calculate_speak_score(
        self,
        agent: Agent,
        triggering_message: Optional[ChatMessage],
        chat_context: Optional[Dict],
        participant_context: Optional[Dict],
        recent_messages: List[ChatMessage],
        turn_index: int = 0
    ) -> float:
        """
        Calculates a 'Speak Score' (0.0 to 1.0) based on social relevance.
        Now treats agents as peers.
        """
        score = 0.2 # Restored base baseline
        
        if not triggering_message:
            return score

        content_lower = triggering_message.content.lower()
        
        is_direct_address = agent.name.lower() in content_lower
        is_question = content_lower.endswith('?')

        # 0. Group Address Boost (+0.1)
        group_indicators = ["everyone", "guys", "all", "team", "you all"]
        if any(w in content_lower for w in group_indicators):
            score += 0.1

        # 1. Direct Address (+0.6)
        if is_direct_address:
            score += 0.6
            
        # 2. Question Targeting (+0.3)
        if is_question and is_direct_address:
            score += 0.3

        # 3. Message Priority Baseline (+0.2)
        # Every message carries a baseline weight of attention
        score += 0.2

        # 4. Persistence of unresolved items (+0.1)
        if participant_context and participant_context.get("unresolved_for_me"):
            score += 0.1

        # 5. Topic Relevance (+0.1)
        if chat_context and "active_topics" in chat_context:
            for topic in chat_context["active_topics"]:
                if isinstance(topic, dict) and agent.name in topic.get("contributors", []):
                    score += 0.1
                    break

        # 6. Global Initiative Factor (+0.05) if everyone is quiet
        if not any(m.sender_agent_id == agent.id for m in recent_messages[-4:]):
            score += 0.05

        # 7. MOMENTUM DECAY (Mathematical winding down)
        # Every turn in a chain reduces interest naturally for people not addressed
        if turn_index > 0 and not is_direct_address:
            score -= (turn_index * 0.05)

        # 8. SCALE AND DAMPENING
        # If directly addressed, ensure a high score floor for certainty
        if is_direct_address and is_question:
            score = max(score, 0.7)

        return max(0.0, min(score, 1.0))


# Global singleton
agent_orchestrator = AgentOrchestrator()
