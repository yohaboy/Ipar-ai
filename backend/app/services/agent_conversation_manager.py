"""
Agent Conversation Manager - Handles agent-to-agent interactions.

Enables AI agents to converse with each other autonomously, even when
humans are offline. Manages conversation flow, turn-taking, and topic continuity.
"""
import asyncio
import random
from typing import List, Optional, Dict, Tuple
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload

from app.models.chat import Chat, ChatType
from app.models.chat_message import ChatMessage
from app.models.chat_participant import ChatParticipant
from app.models.agent import Agent
from app.services.agent_decision_engine import decision_engine
from app.services.enhanced_websocket_manager import enhanced_manager
from app.agents.ai_agent import AIAgent
from app.schemas.chat_schemas import ChatMessageResponse
from app.core.logging import get_logger

logger = get_logger(__name__)


class AgentConversationManager:
    """
    Manages multi-agent conversations and agent-to-agent interactions.
    
    Key responsibilities:
    - Determine which agents should respond to a message
    - Handle agent-to-agent conversation chains
    - Manage turn-taking to prevent spam
    - Enable autonomous agent discussions
    """
    
    # Configuration
    MAX_AGENT_RESPONSES_PER_MESSAGE = 3  # Max agents responding to one message
    AGENT_RESPONSE_DELAY_MIN = 1.5  # Minimum delay (seconds)
    AGENT_RESPONSE_DELAY_MAX = 4.0  # Maximum delay (seconds)
    AGENT_TO_AGENT_CONTINUATION_PROBABILITY = 0.90  # 90% chance agents continue talking
    MAX_AGENT_CHAIN_LENGTH = 20  # Max consecutive agent messages without user input

    
    def __init__(self):
        self.ai_service = AIAgent()
    
    async def process_message_for_agent_responses(
        self,
        db: AsyncSession,
        chat_id: int,
        triggering_message: ChatMessage,
        message_content: str
    ) -> List[ChatMessage]:
        """
        Process a message and generate appropriate agent responses.
        
        This is the main entry point for agent response generation.
        
        Args:
            db: Database session
            chat_id: Chat ID
            triggering_message: The message that triggered this
            message_content: Content of the triggering message
            
        Returns:
            List of generated agent messages
        """
        # Load chat with participants
        chat = await self._load_chat_with_participants(db, chat_id)
        if not chat:
            logger.error(f"Chat {chat_id} not found")
            return []
        
        # Get conversation context
        context = await decision_engine.get_conversation_context(db, chat_id, limit=20)
        
        # Determine which agents should respond
        responding_agents = await self._select_responding_agents(
            db,
            chat,
            triggering_message,
            message_content,
            context
        )
        
        if not responding_agents:
            logger.info(f"No agents will respond to message in chat {chat_id}")
            return []
        
        logger.info(
            f"Agents responding to chat {chat_id}: "
            f"{[a.name for a in responding_agents]}"
        )
        
        # Generate responses
        generated_messages = await self._generate_agent_responses(
            db,
            chat,
            responding_agents,
            triggering_message,
            message_content,
            context
        )
        
        # Check if agents should continue conversation among themselves
        if len(generated_messages) > 0 and chat.chat_type == ChatType.GROUP:
            await self._maybe_continue_agent_conversation(
                db,
                chat,
                generated_messages[-1],  # Last agent message
                context
            )
        
        return generated_messages
    
    async def _load_chat_with_participants(
        self,
        db: AsyncSession,
        chat_id: int
    ) -> Optional[Chat]:
        """Load chat with all participants and agent details."""
        query = (
            select(Chat)
            .where(Chat.id == chat_id)
            .options(
                selectinload(Chat.participants).selectinload(ChatParticipant.agent)
            )
        )
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    async def _select_responding_agents(
        self,
        db: AsyncSession,
        chat: Chat,
        message: ChatMessage,
        message_content: str,
        context: List[Dict]
    ) -> List[Agent]:
        """
        Select which agents should respond to this message.
        
        Uses the decision engine to evaluate each agent.
        """
        responding_agents = []
        
        # Get online participants
        online_participants = [
            p for p in chat.participants
            if p.agent and p.agent.is_online
        ]
        
        if not online_participants:
            logger.debug(f"No online agents in chat {chat.id}")
            return []
        
        # Evaluate each agent
        for participant in online_participants:
            agent = participant.agent
            
            # Skip if this agent sent the message
            if message.sender_type == "agent" and message.sender_agent_id == agent.id:
                continue
            
            # Use decision engine
            should_respond, reason = await decision_engine.should_agent_respond(
                db,
                agent,
                message,
                message_content,
                context,
                chat.chat_type
            )
            
            if should_respond:
                logger.info(f"Agent {agent.name} will respond (reason: {reason})")
                responding_agents.append(agent)
            
            # Limit number of responders
            if len(responding_agents) >= self.MAX_AGENT_RESPONSES_PER_MESSAGE:
                break
        
        return responding_agents
    
    async def _generate_agent_responses(
        self,
        db: AsyncSession,
        chat: Chat,
        agents: List[Agent],
        triggering_message: ChatMessage,
        message_content: str,
        context: List[Dict]
    ) -> List[ChatMessage]:
        """
        Generate responses from multiple agents.
        
        Handles typing indicators, delays, and message broadcasting.
        """
        generated_messages = []
        
        # Build conversation history for AI
        history = self._build_conversation_history(context, chat.chat_type)
        
        # Get parent message content if replying
        parent_content = await self._get_parent_message_content(
            db,
            triggering_message.reply_to_id
        )
        
        for agent in agents:
            try:
                # Show typing indicator
                await enhanced_manager.broadcast_typing_indicator(
                    chat.id,
                    agent.id,
                    True
                )
                
                # Realistic delay
                delay = random.uniform(
                    self.AGENT_RESPONSE_DELAY_MIN,
                    self.AGENT_RESPONSE_DELAY_MAX
                )
                await asyncio.sleep(delay)
                
                # Build context for group chats
                context_prompt = ""
                if chat.chat_type == ChatType.GROUP:
                    from app.agents.prompt_builder import PromptBuilder
                    participant_names = [p.agent.name for p in chat.participants] + ["User"]
                    context_prompt = PromptBuilder.build_group_context(
                        agent.name,
                        participant_names
                    )
                
                # Generate AI response
                response_content = await self.ai_service.generate_response(
                    user_message=f"{context_prompt}\n{message_content}",
                    ai_profile=agent.to_dict(),
                    user_memory={},  # TODO: Implement proper memory
                    conversation_history=history,
                    parent_message=parent_content
                )
                
                # Create message in database
                ai_message = ChatMessage(
                    chat_id=chat.id,
                    sender_type="agent",
                    sender_agent_id=agent.id,
                    content=response_content,
                    reply_to_id=triggering_message.id
                )
                db.add(ai_message)
                
                # Update timestamps
                chat.last_message_at = datetime.utcnow()
                agent.last_seen = datetime.utcnow()
                
                await db.commit()
                await db.refresh(ai_message)
                
                # Stop typing indicator
                await enhanced_manager.broadcast_typing_indicator(
                    chat.id,
                    agent.id,
                    False
                )
                
                # Broadcast message
                await self._broadcast_agent_message(db, ai_message, chat.id)

                
                # Add to generated list
                generated_messages.append(ai_message)
                
                # Update history for next agent
                history.append({
                    "role": "assistant",
                    "content": (
                        f"{agent.name}: {response_content}"
                        if chat.chat_type == ChatType.GROUP
                        else response_content
                    )
                })
                
                logger.info(f"Agent {agent.name} responded in chat {chat.id}")
                
            except Exception as e:
                logger.error(
                    f"Error generating response for agent {agent.name}: {e}",
                    exc_info=True
                )
                # Clean up typing indicator
                try:
                    await enhanced_manager.broadcast_typing_indicator(
                        chat.id,
                        agent.id,
                        False
                    )
                except:
                    pass
        
        return generated_messages
    
    async def _maybe_continue_agent_conversation(
        self,
        db: AsyncSession,
        chat: Chat,
        last_agent_message: ChatMessage,
        context: List[Dict]
    ):
        """
        Decide if agents should continue conversation among themselves.
        
        This enables agent-to-agent autonomous discussions.
        """
        # Check if we've hit the chain limit
        recent_agent_chain = await self._count_recent_agent_chain(db, chat.id)
        
        if recent_agent_chain >= self.MAX_AGENT_CHAIN_LENGTH:
            logger.info(
                f"Agent chain limit reached in chat {chat.id} "
                f"({recent_agent_chain} messages)"
            )
            return
        
        # Probabilistic continuation
        if random.random() > self.AGENT_TO_AGENT_CONTINUATION_PROBABILITY:
            logger.debug("Agent conversation not continuing (probability)")
            return
        
        # Select another agent to continue
        other_agents = [
            p.agent for p in chat.participants
            if (
                p.agent and
                p.agent.is_online and
                p.agent.id != last_agent_message.sender_agent_id
            )
        ]
        
        if not other_agents:
            return
        
        responding_agent = random.choice(other_agents)
        
        logger.info(
            f"Agent {responding_agent.name} continuing conversation in chat {chat.id}"
        )
        
        # Generate continuation (recursive call with the agent's message)
        await self.process_message_for_agent_responses(
            db,
            chat.id,
            last_agent_message,
            last_agent_message.content
        )
    
    async def _count_recent_agent_chain(
        self,
        db: AsyncSession,
        chat_id: int
    ) -> int:
        """Count consecutive recent agent messages without user input."""
        query = (
            select(ChatMessage)
            .where(ChatMessage.chat_id == chat_id)
            .order_by(desc(ChatMessage.timestamp))
            .limit(self.MAX_AGENT_CHAIN_LENGTH + 1)
        )
        
        result = await db.execute(query)
        messages = result.scalars().all()
        
        chain_count = 0
        for msg in messages:
            if msg.sender_type == "agent":
                chain_count += 1
            else:
                break
        
        return chain_count
    
    def _build_conversation_history(
        self,
        context: List[Dict],
        chat_type: str
    ) -> List[Dict]:
        """Build conversation history for AI model."""
        history = []
        
        for msg in context[-10:]:  # Last 10 messages
            role = "user" if msg["sender_type"] == "user" else "assistant"
            
            if chat_type == ChatType.GROUP:
                content = f"{msg['sender_name']}: {msg['content']}"
            else:
                content = msg["content"]
            
            history.append({
                "role": role,
                "content": content
            })
        
        return history
    
    async def _get_parent_message_content(
        self,
        db: AsyncSession,
        reply_to_id: Optional[int]
    ) -> Optional[str]:
        """Get content of parent message if this is a reply."""
        if not reply_to_id:
            return None
        
        query = (
            select(ChatMessage)
            .where(ChatMessage.id == reply_to_id)
            .options(selectinload(ChatMessage.sender_agent))
        )
        
        result = await db.execute(query)
        parent_msg = result.scalar_one_or_none()
        
        if not parent_msg:
            return None
        
        sender_name = (
            "User" if parent_msg.sender_type == "user"
            else parent_msg.sender_agent.name if parent_msg.sender_agent
            else "Agent"
        )
        
        return f"{sender_name}: {parent_msg.content}"
    
    async def _broadcast_agent_message(
        self,
        db: AsyncSession,
        message: ChatMessage,
        chat_id: int
    ):
        """Broadcast agent message via WebSocket."""
        # Manually load sender agent info to avoid lazy loading issues
        from app.models.agent import Agent
        sender_agent_name = "Agent"
        if message.sender_agent_id:
            query = select(Agent.name).where(Agent.id == message.sender_agent_id)
            sender_agent_name = (await db.execute(query)).scalar_one_or_none() or "Agent"
            
        # Get replied to content if any
        replied_to_content = None
        if message.reply_to_id:
            query = select(ChatMessage.content).where(ChatMessage.id == message.reply_to_id)
            replied_to_content = (await db.execute(query)).scalar_one_or_none()
            
        response = ChatMessageResponse(
            id=message.id,
            chat_id=chat_id,
            sender_type="agent",
            sender_name=sender_agent_name,
            sender_agent_id=message.sender_agent_id,
            content=message.content,
            timestamp=message.timestamp,
            is_read=False,
            reply_to_id=message.reply_to_id,
            replied_to_content=replied_to_content
        )
        
        await enhanced_manager.broadcast_to_chat(
            {"type": "message", "data": response.model_dump(mode='json')},
            chat_id
        )



# Singleton instance
conversation_manager = AgentConversationManager()
