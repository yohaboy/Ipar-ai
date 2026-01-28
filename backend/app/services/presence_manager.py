"""
Advanced Presence System.
Manages agent online/offline cycles using an engagement-optimized algorithm
and handles catch-up replies for messages sent while agents were offline.
"""
import random
import asyncio
from datetime import datetime, time, timedelta
from typing import List
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload

from app.db.session import AsyncSessionLocal
from app.models.agent import Agent
from app.models.chat import Chat, ChatType
from app.models.chat_participant import ChatParticipant
from app.models.chat_message import ChatMessage
from app.core.logging import get_logger
from app.services.enhanced_websocket_manager import enhanced_manager as manager

logger = get_logger(__name__)

class PresenceManager:
    """
    Manages realistic AI presence cycles and catch-up logic.
    Optimized to create user attachment via variable availability.
    """
    
    def __init__(self):
        # We'll use a local cache of recent user activity to influence agents
        self.last_user_activity = {} # user_id -> last_activity_time

    def report_user_activity(self, user_id: int):
        """Called when a user sends a message or performs an action."""
        self.last_user_activity[user_id] = datetime.utcnow()

    async def run_cycle(self):
        """Main loop called periodically to update agent statuses."""
        async with AsyncSessionLocal() as db:
            try:
                # 1. Fetch all agents
                result = await db.execute(select(Agent))
                agents = result.scalars().all()
                
                now = datetime.utcnow()
                hour = now.hour # UTC hour
                
                for agent in agents:
                    was_offline = not agent.is_online
                    
                    # Check if any linked user is active
                    user_is_active = await self._get_active_users_for_agent(agent.id, db)
                    
                    # 2. Complex Online/Offline Algorithm
                    should_be_online = self._calculate_presence(agent, hour, now, user_is_active)
                    
                    if should_be_online != agent.is_online:
                        agent.is_online = should_be_online
                        agent.last_seen = now
                        
                        status = "ONLINE" if should_be_online else "OFFLINE"
                        logger.info(f"Presence Event: Agent {agent.name} is now {status}")
                        
                        # Find all chats this agent is in to perform targeted broadcasts
                        chat_query = select(ChatParticipant.chat_id).where(ChatParticipant.agent_id == agent.id)
                        chat_ids = (await db.execute(chat_query)).scalars().all()
                        
                        presence_msg = {
                            "type": "presence",
                            "data": {
                                "agent_id": agent.id,
                                "is_online": agent.is_online,
                                "last_seen": agent.last_seen.isoformat()
                            }
                        }

                        # Broadcast to each chat channel specifically
                        for cid in chat_ids:
                             await manager.broadcast_to_chat(presence_msg, cid)

                        # 3. If agent just came online, trigger catch-up for all their users
                        if was_offline and should_be_online:
                            asyncio.create_task(self._process_catch_up(agent.id))

                        
                    # 4. Chance for random chatter if in a group and agents are online
                    if agent.is_online and random.random() < 0.05: # 5% chance per cycle
                        asyncio.create_task(self._trigger_random_chatter(agent.id))
                
                await db.commit()
            except Exception as e:
                logger.error(f"Error in presence cycle: {e}")

    async def _get_active_users_for_agent(self, agent_id: int, db) -> bool:
        """Check if any user linked to this agent is currently active."""
        # Get all users who have this agent
        query = select(Chat).join(ChatParticipant).where(ChatParticipant.agent_id == agent_id)
        result = await db.execute(query)
        user_ids = [c.user_id for c in result.scalars().all()]
        
        now = datetime.utcnow()
        for uid in user_ids:
            last_active = self.last_user_activity.get(uid)
            if last_active and (now - last_active).total_seconds() < 1200: # Active in last 20 mins
                return True
        return False

    def _calculate_presence(self, agent: Agent, utc_hour: int, now: datetime, user_is_active: bool = False) -> bool:
        """
        Engineered for engagement:
        - Higher activity during 'social' hours.
        - Occasional 'unavailable' stretches to create longing/scarcity.
        - Spikes in availability if users they care about are active.
        """
        # Base probability by time of day
        is_social_hours = 7 <= utc_hour <= 23
        base_prob = 0.4 if is_social_hours else 0.1
        
        # If user is active, boost the probability significantly (Stalking/Attachment mode)
        if user_is_active:
            base_prob = 0.8  # 80% chance to be online if user is active
            
        time_since_last_seen = (now - agent.last_seen).total_seconds()
        
        if agent.is_online:
            # If user is active, stay online unless fatigue is very high
            if user_is_active and time_since_last_seen < 10800: # 3 hours
                return True
                
            # Fatigue limit: If online for more than 2 hours, higher chance to go sleep
            if time_since_last_seen > 7200:
                return random.random() > 0.6
            return random.random() < 0.95
        else:
            # If offline, check if they should 'wake up'
            if random.random() < base_prob:
                return True
            return False

    async def _process_catch_up(self, agent_id: int):
        """When an agent comes online, they check for missed messages and reply."""
        from app.api.chats import _generate_ai_responses # We'll need to refactor this slightly or call a specialized version
        
        async with AsyncSessionLocal() as db:
            # 1. Find all chats where this agent is a participant
            query = (
                select(Chat)
                .join(ChatParticipant)
                .where(ChatParticipant.agent_id == agent_id)
            )
            result = await db.execute(query)
            chats = result.scalars().all()
            
            for chat in chats:
                # 2. Check the last message in the chat
                # If the last message was from a user AND has no reply from this agent...
                last_msg_query = (
                    select(ChatMessage)
                    .where(ChatMessage.chat_id == chat.id)
                    .order_by(ChatMessage.timestamp.desc())
                    .limit(1)
                )
                last_msg = (await db.execute(last_msg_query)).scalar_one_or_none()
                
                if last_msg and last_msg.sender_type == "user":
                    # Check if agent already has a message in the last 3 messages
                    recent_msgs_query = (
                        select(ChatMessage)
                        .where(ChatMessage.chat_id == chat.id)
                        .order_by(ChatMessage.timestamp.desc())
                        .limit(3)
                    )
                    recent_msgs = (await db.execute(recent_msgs_query)).scalars().all()
                    has_replied = any(m.sender_agent_id == agent_id for m in recent_msgs)
                    
                    if not has_replied:
                        # The agent missed this! Reply now.
                        logger.info(f"Agent {agent_id} catching up on missed message in chat {chat.id}")
                        from app.api.chats import _generate_ai_responses
                        # Add a small hint that they just got back
                        await _generate_ai_responses(chat.id, f"(Just noticed this) {last_msg.content}")
                        # Add a small delay between catch-ups if in multiple chats
                        await asyncio.sleep( random.uniform(2, 5))

    async def _trigger_random_chatter(self, agent_id: int):
        """Randomly trigger an agent to say something in a group chat."""
        from app.api.chats import _generate_ai_responses
        async with AsyncSessionLocal() as db:
            # Find group chats with this agent
            query = (
                select(Chat)
                .join(ChatParticipant)
                .where(Chat.chat_type == ChatType.GROUP, ChatParticipant.agent_id == agent_id)
            )
            chats = (await db.execute(query)).scalars().all()
            if not chats:
                return
            
            chat = random.choice(chats)
            
            # Check if anyone is actually there to hear it (recent activity)
            now = datetime.utcnow()
            if (now - chat.last_message_at).total_seconds() > 3600: # 1 hour of silence
                return
            
            # Trigger response based on last message content
            last_msg_query = select(ChatMessage).where(ChatMessage.chat_id == chat.id).order_by(ChatMessage.timestamp.desc()).limit(1)
            last_msg = (await db.execute(last_msg_query)).scalar_one_or_none()
            
            if last_msg and last_msg.sender_agent_id != agent_id:
                logger.info(f"Agent {agent_id} initiating random chatter in chat {chat.id}")
                await _generate_ai_responses(chat.id, last_msg.content)

    async def start_loop(self):
        """Infinite loop for the presence manager."""
        logger.info("Advanced Presence Manager started.")
        while True:
            await self.run_cycle()
            # Run simulation every 5 minutes
            await asyncio.sleep(300)

presence_manager = PresenceManager()
