"""Orchestration service for triggering and managing AI responses."""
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

            # Load recent conversation history (Short-term context: sliding window 15 messages)
            # This selection is O(n) where n is small (15)
            msg_result = await db.execute(
                select(ChatMessage)
                .where(ChatMessage.chat_id == chat_id)
                .order_by(ChatMessage.created_at.desc())
                .limit(15)
            )
            # Reversing to get chronological order [oldest -> newest]
            recent_messages = msg_result.scalars().all()[::-1]

            # Initialize Context Service
            context_service = ContextService(db)

            # Trigger long-term memory update asynchronously (User Memory)
            # Find the actual message content from the triggering message
            trigger_msg_res = await db.execute(select(ChatMessage).where(ChatMessage.id == triggering_message_id))
            trigger_msg = trigger_msg_res.scalar_one_or_none()
            if trigger_msg and trigger_msg.content:
                # We trigger it but don't await it to avoid blocking the response flow
                # In a full production system, use BackgroundTasks or a task queue.
                asyncio.create_task(context_service.trigger_long_term_memory_update(
                    user_id=chat.user_id,
                    agent_id=chat.participants[0].agent_id, # Simplified for personal chats
                    message_content=trigger_msg.content
                ))

            # Update Medium-Term Context asynchronously (Conversation State)
            # Every 5 messages, we analyze the conversation state (topic, tone, etc.)
            await context_service.update_medium_term_context(chat, recent_messages)

            # Identify which agents should respond.
            all_agents = [p.agent for p in chat.participants]
            
            if chat.chat_type == ChatType.PERSONAL:
                agents_to_respond = all_agents
            else:
                num_to_pick = min(len(all_agents), random.randint(1, 3))
                agents_to_respond = random.sample(all_agents, num_to_pick)

            logger.info(f"Agents identified for response: {[a.name for a in agents_to_respond]}")

            for i, agent in enumerate(agents_to_respond):
                try:
                    if chat.chat_type == ChatType.GROUP and i > 0:
                        delay = random.uniform(
                            settings.GROUP_TURN_DELAY_MIN,
                            settings.GROUP_TURN_DELAY_MAX
                        )
                        logger.info(f"Group chat: Waiting {delay:.2f}s before {agent.name} responds")
                        await asyncio.sleep(delay)

                    logger.debug(f"Generating response for agent: {agent.name}")
                    
                    # 1. Fetch Long-Term Context (User Memory/Preferences)
                    long_term_context = await context_service.get_long_term_context(
                        user_id=chat.user_id,
                        agent_id=agent.id
                    )
                    
                    # 2. Build layered context
                    # Order: Governing -> Personality -> Long-Term -> Medium-Term -> Short-Term
                    context = await build_context(
                        db=db,
                        agent=agent,
                        user=chat.user,
                        recent_messages=recent_messages,
                        is_group=chat.chat_type == ChatType.GROUP,
                        long_term_context=long_term_context,
                        medium_term_context=chat.context_state
                    )
                    
                    logger.info(f"Tiered context built for {agent.name}. ST: {len(recent_messages)}, MT: {bool(chat.context_state)}, LT: {bool(long_term_context)}")
                    
                    logger.info(f"Context built for {agent.name} with {len(context)} messages")

                    # 2. Generate response text from LLM
                    response_text = await generate_agent_response(context, agent)

                    if not response_text:
                        continue

                    # 3. Create and save the AI message
                    ai_msg = ChatMessage(
                        chat_id=chat_id,
                        sender_agent_id=agent.id,
                        content=response_text,
                        created_at=datetime.utcnow()
                    )
                    db.add(ai_msg)
                    await db.flush() # Sync with DB to get IDs
                    
                    # 4. Update chat's last activity
                    chat.last_message_at = ai_msg.created_at

                    # 5. Broadcast to the user via WebSocket
                    await enhanced_manager.broadcast_to_chat(
                        {
                            "type": "message",
                            "data": ai_msg.to_dict()
                        },
                        chat_id
                    )
                    
                    # Add this message to recent_messages so the next agent (in group) sees it
                    recent_messages.append(ai_msg)
                    
                    logger.info(f"AI Response sent: agent={agent.name}, chat={chat_id}")

                except Exception as e:
                    logger.error(f"Error generating individual response for {agent.name}: {e}", exc_info=True)

            # Commit all AI messages and chat updates
            await db.commit()
            
        except Exception as e:
            logger.error(f"Global error in AgentOrchestrator: {e}", exc_info=True)
            await db.rollback()

# Global singleton
agent_orchestrator = AgentOrchestrator()
