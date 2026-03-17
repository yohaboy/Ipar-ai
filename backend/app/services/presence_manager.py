import asyncio
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.db.session import AsyncSessionLocal
from app.models.agent import Agent
from app.models.chat import Chat, ChatType
from app.models.chat_participant import ChatParticipant
from app.core.logging import get_logger
from app.services.enhanced_websocket_manager import enhanced_manager as manager

logger = get_logger(__name__)

# Human-like presence rules (Online Min, Online Max, Offline Min, Offline Max) in minutes
PRESENCE_RULES = [
    (6, 10, 2, 4), (8, 12, 3, 5), (10, 15, 3, 6), (12, 18, 4, 7),
    (15, 20, 5, 8), (18, 25, 6, 10), (20, 30, 7, 12), (22, 35, 6, 11),
    (25, 40, 8, 14), (28, 45, 10, 15), (30, 50, 10, 18), (35, 55, 12, 20),
    (40, 60, 10, 15), (45, 70, 12, 18), (50, 75, 15, 20), (12, 20, 3, 5),
    (16, 24, 4, 6), (20, 28, 5, 7), (24, 36, 6, 9), (30, 45, 7, 10)
]

class PresenceScheduler:
    def __init__(self, chat_id: int):
        self.chat_id = chat_id
        self.current_state = "ONLINE"  # Start online
        self.current_rule = None
        self.transition_time = datetime.utcnow()
        self._reset_schedule()

    def _reset_schedule(self):
        self.current_rule = random.choice(PRESENCE_RULES)
        on_min, on_max, off_min, off_max = self.current_rule
        
        if self.current_state == "ONLINE":
            duration = random.randint(on_min, on_max)
        else:
            duration = random.randint(off_min, off_max)
            
        self.transition_time = datetime.utcnow() + timedelta(minutes=duration)
        logger.debug(f"Scheduler for chat {self.chat_id}: Next state {'OFFLINE' if self.current_state == 'ONLINE' else 'ONLINE'} in {duration} mins")

    def update(self) -> bool:
        """Returns True if state changed."""
        now = datetime.utcnow()
        if now >= self.transition_time:
            self.current_state = "OFFLINE" if self.current_state == "ONLINE" else "ONLINE"
            self._reset_schedule()
            return True
        return False

class MessageQueue:
    def __init__(self):
        self.queued_messages: Dict[int, List[int]] = {} # chat_id -> [message_ids]

    def store_message(self, chat_id: int, message_id: int):
        if chat_id not in self.queued_messages:
            self.queued_messages[chat_id] = []
        self.queued_messages[chat_id].append(message_id)
        logger.info(f"Queued message {message_id} for chat {chat_id} (Agent OFFLINE)")

    def get_pending(self, chat_id: int) -> List[int]:
        return self.queued_messages.pop(chat_id, [])

class PresenceManager:    
    def __init__(self):
        self.last_user_activity = {} # user_id -> last_activity_time
        self.schedulers: Dict[int, PresenceScheduler] = {} # chat_id -> PresenceScheduler
        self.message_queue = MessageQueue()

    def report_user_activity(self, user_id: int):
        """Register interaction to influence agent sleep cycles."""
        now = datetime.utcnow()
        self.last_user_activity[user_id] = now
        # Prune old activity to prevent memory leaks (1% chance per call)
        if random.random() < 0.01:
            self.last_user_activity = {
                uid: act for uid, act in self.last_user_activity.items()
                if (now - act).total_seconds() < 1800 # 30 min limit
            }

    async def run_cycle(self):
        """
        Scheduled state maintenance.
        Maintains silent state if no status flips occur.
        """
        async with AsyncSessionLocal() as db:
            try:
                now = datetime.utcnow()
                # Find users active on THIS node (last 30 mins)
                active_user_ids = [
                    uid for uid, last_act in self.last_user_activity.items()
                    if (now - last_act).total_seconds() < 1800
                ]
                
                if not active_user_ids:
                    return

                # 1. Update Human-Like Schedulers for active personal chats
                from app.models.chat import Chat
                chat_query = (
                    select(Chat)
                    .where(Chat.chat_type == ChatType.PERSONAL)
                    .where(Chat.user_id.in_(active_user_ids))
                    .options(selectinload(Chat.participants).selectinload(ChatParticipant.agent))
                )
                chats = (await db.execute(chat_query)).scalars().all()
                active_personal_agent_ids = set()

                for chat in chats:
                    if chat.id not in self.schedulers:
                        self.schedulers[chat.id] = PresenceScheduler(chat.id)
                    
                    state_changed = self.schedulers[chat.id].update()
                    is_online = self.schedulers[chat.id].current_state == "ONLINE"
                    
                    # Track which agents are currently processing a personal chat online state
                    if chat.participants:
                        agent = chat.participants[0].agent
                        active_personal_agent_ids.add(agent.id)

                        if state_changed:
                            # TRIGGER BROADCAST for state change
                            agent.is_online = is_online
                            agent.last_seen = now
                            logger.info(f"Presence Event (Personal): Agent {agent.name} in chat {chat.id} is now {self.schedulers[chat.id].current_state}")
                            
                            payload = {
                                "type": "presence",
                                "data": {
                                    "agent_id": agent.id,
                                    "is_online": is_online,
                                    "last_seen": agent.last_seen.isoformat()
                                }
                            }
                            await manager.broadcast_to_chat(payload, chat.id)
                            
                            if is_online:
                                asyncio.create_task(self._process_pending_queue(chat.id))

                # 2. Global agent presence logic (primarily for group agents or fallback)
                agent_query = (
                    select(Agent)
                    .join(ChatParticipant, ChatParticipant.agent_id == Agent.id)
                    .join(Chat, Chat.id == ChatParticipant.chat_id)
                    .where(Chat.user_id.in_(active_user_ids))
                    .distinct()
                )
                result = await db.execute(agent_query)
                agents = result.scalars().all()
                
                for agent in agents:
                    # Skip if already handled by personal chat scheduler in this cycle
                    if agent.id in active_personal_agent_ids:
                        continue

                    was_online = agent.is_online
                    user_is_active = await self._is_linked_user_active(agent.id, db)
                    should_be_online = self._evaluate_state(agent, now, user_is_active)
                    
                    if should_be_online != was_online:
                        agent.is_online = should_be_online
                        agent.last_seen = now
                        
                        logger.info(f"Presence Event: Agent {agent.name} is now {'ONLINE' if should_be_online else 'OFFLINE'}")
                        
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

    def is_agent_offline(self, chat_id: int) -> bool:
        """Check if agent is human-like offline for this chat."""
        scheduler = self.schedulers.get(chat_id)
        if scheduler and scheduler.current_state == "OFFLINE":
            return True
        return False

    async def _process_pending_queue(self, chat_id: int):
        """Process messages queued while agent was offline."""
        from app.services.agent_orchestrator import agent_orchestrator
        pending_ids = self.message_queue.get_pending(chat_id)
        if not pending_ids:
            return

        logger.info(f"Processing {len(pending_ids)} pending messages for chat {chat_id}")
        for msg_id in pending_ids:
            try:
                async with AsyncSessionLocal() as db:
                    await agent_orchestrator.handle_user_message(db, chat_id, msg_id)
                    await db.commit()
                # Natural gap between responses
                await asyncio.sleep(2)
            except Exception as e:
                logger.error(f"Error processing pending message {msg_id}: {e}")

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
                
                # PERSONAL CHAT CHECK: Respect scheduler
                if chat.chat_type == ChatType.PERSONAL:
                    if chat.id not in self.schedulers:
                        self.schedulers[chat.id] = PresenceScheduler(chat.id)
                    
                    if self.schedulers[chat.id].current_state == "OFFLINE":
                        # If offline in scheduler, don't force online
                        continue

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

    async def _scan_for_silence(self):
        """Identifies chats where re-engagement might be needed."""
        from app.services.agent_orchestrator import agent_orchestrator
        from app.models.chat import Chat
        
        async with AsyncSessionLocal() as db:
            try:
                now = datetime.utcnow()
                
                # Isolation Rule: Only scan chats for users active on THIS instance.
                # This prevents "noise" in logs/CPU from thousands of other active users in a scaled system.
                active_user_ids = [
                    uid for uid, last_act in self.last_user_activity.items()
                    if (now - last_act).total_seconds() < 180 # 3 minutes
                ]
                
                if not active_user_ids:
                    return

                # We only check active chats for locally active users
                query = select(Chat.id).where(
                    Chat.is_active == True,
                    Chat.user_id.in_(active_user_ids)
                )
                chat_ids = (await db.execute(query)).scalars().all()
                
                async def run_silence_eval(c_id: int):
                    async with AsyncSessionLocal() as runner_db:
                        await agent_orchestrator.handle_silence(runner_db, c_id)

                for cid in chat_ids:
                    # Each re-engagement evaluation must have its own session to avoid concurrent transaction errors
                    asyncio.create_task(run_silence_eval(cid))
                    
            except Exception as e:
                logger.error(f"Error in silence scan: {e}")

    async def start_loop(self):
        """Maintenance loop – quiet unless state changes."""
        logger.info("Event-driven Presence System Initialized.")
        
        # Initial wait to let system warm up
        await asyncio.sleep(10)
        
        while True:
            # Presence logic (every cycle for now, could be dampened)
            await self.run_cycle()
            
            # Silence discovery (every 60s)
            await self._scan_for_silence()
            
            await asyncio.sleep(60) 

presence_manager = PresenceManager()
