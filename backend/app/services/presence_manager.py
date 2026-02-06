"""
Advanced Presence System.
Deterministic and event-driven agent availability management.
"""
import asyncio
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.db.session import AsyncSessionLocal
from app.models.agent import Agent
from app.models.chat_participant import ChatParticipant
from app.core.logging import get_logger
from app.services.enhanced_websocket_manager import enhanced_manager as manager

logger = get_logger(__name__)

class PresenceManager:
    """
    Handles AI agent presence with deterministic state transitions.
    Broadcasting occurs ONLY strictly on status changes.
    """
    
    def __init__(self):
        self.last_user_activity = {} # user_id -> last_activity_time

    def report_user_activity(self, user_id: int):
        """Register interaction to influence agent sleep cycles."""
        self.last_user_activity[user_id] = datetime.utcnow()

    async def run_cycle(self):
        """
        Scheduled state maintenance.
        Maintains silent state if no status flips occur.
        """
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(select(Agent))
                agents = result.scalars().all()
                now = datetime.utcnow()
                
                for agent in agents:
                    was_online = agent.is_online
                    
                    # Logic: Deterministic inactivity timeout
                    # If offline, wake up if time matches base availability
                    # If online, go offline only if idle for > 30 mins
                    user_is_active = await self._is_linked_user_active(agent.id, db)
                    should_be_online = self._evaluate_state(agent, now, user_is_active)
                    
                    if should_be_online != was_online:
                        # STATE CHANGE EVENT -> TRIGGER BROADCAST
                        agent.is_online = should_be_online
                        agent.last_seen = now
                        
                        logger.info(f"Presence Event: Agent {agent.name} is now {'ONLINE' if should_be_online else 'OFFLINE'}")
                        
                        # Find targeted channels
                        chat_ids = (await db.execute(
                            select(ChatParticipant.chat_id).where(ChatParticipant.agent_id == agent.id)
                        )).scalars().all()
                        
                        payload = {
                            "type": "presence",
                            "data": {
                                "agent_id": agent.id,
                                "is_online": agent.is_online,
                                "last_seen": agent.last_seen.isoformat()
                            }
                        }
                        
                        for cid in chat_ids:
                            await manager.broadcast_to_chat(payload, cid)

                        if not was_online and should_be_online:
                            asyncio.create_task(self._trigger_catch_up(agent.id))
                
                await db.commit()
            except Exception as e:
                logger.error(f"Error in presence cycle: {e}")

    def _evaluate_state(self, agent: Agent, now: datetime, user_active: bool) -> bool:
        """Deterministic evaluation of agent state."""
        # Simple rule: If user is active, agent MUST be online.
        if user_active:
            return True
        
        # Idle rule: If online for > 4 hours with no activity, go offline
        time_online = (now - agent.last_seen).total_seconds()
        if agent.is_online and time_online > 14400:
            return False
            
        return agent.is_online

    async def _is_linked_user_active(self, agent_id: int, db) -> bool:
        """Check for active user sessions."""
        now = datetime.utcnow()
        # Find all users associated with this agent via their chats
        from app.models.chat import Chat
        user_ids = (await db.execute(
            select(Chat.user_id)
            .join(ChatParticipant, ChatParticipant.chat_id == Chat.id)
            .where(ChatParticipant.agent_id == agent_id)
        )).scalars().all()
        
        for uid in user_ids:
            last_act = self.last_user_activity.get(uid)
            if last_act and (now - last_act).total_seconds() < 1800: # 30 mins
                return True
        return False

    async def _trigger_catch_up(self, agent_id: int):
        """Handle missed messages when agent wakes up. Separated from main loop."""
        # This is a domain event reaction, not a timed broadcast.
        pass

    async def ensure_agents_online(self, chat_id: int, db):
        """Forcefully update presence for agents in a specific chat if user is active."""
        try:
            from app.models.chat import Chat
            chat_res = await db.execute(
                select(Chat)
                .where(Chat.id == chat_id)
                .options(selectinload(Chat.participants).selectinload(ChatParticipant.agent))
            )
            chat = chat_res.scalar_one_or_none()
            if not chat:
                return

            now = datetime.utcnow()
            last_act = self.last_user_activity.get(chat.user_id)
            user_active = last_act and (now - last_act).total_seconds() < 1800

            if not user_active:
                return

            for p in chat.participants:
                agent = p.agent
                if not agent.is_online:
                    agent.is_online = True
                    agent.last_seen = now
                    logger.info(f"Presence Fix: Agent {agent.name} forced ONLINE due to chat activity")
                    
                    # Broadcast status change
                    payload = {
                        "type": "presence",
                        "data": {
                            "agent_id": agent.id,
                            "is_online": True,
                            "last_seen": agent.last_seen.isoformat()
                        }
                    }
                    await manager.broadcast_to_chat(payload, chat_id)
            
            await db.flush()
        except Exception as e:
            logger.error(f"Error ensuring agents online: {e}")

    async def start_loop(self):
        """Maintenance loop – quiet unless state changes."""
        logger.info("Event-driven Presence System Initialized.")
        while True:
            await self.run_cycle()
            await asyncio.sleep(300) # Check every 5 mins

presence_manager = PresenceManager()
