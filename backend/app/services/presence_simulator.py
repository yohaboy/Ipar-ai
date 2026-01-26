"""AI Agent presence simulator - simulates online/offline status."""
import random
from datetime import datetime, timedelta
from typing import List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent_clone import AgentClone
from app.models.chat_participant import ChatParticipant, ParticipantType
from app.services.redis_service import redis_service
from app.services.websocket_manager import manager
from app.core.logging import get_logger

logger = get_logger(__name__)


class PresenceSimulator:
    """
    Simulates AI agent clone presence changes.
    Randomly toggles clones online/offline to simulate realistic behavior.
    """
    
    @staticmethod
    async def toggle_random_clone_presence(db: AsyncSession):
        """
        Randomly select a clone and toggle its presence status.
        This simulates realistic online/offline behavior.
        """
        try:
            # Get all clones
            result = await db.execute(select(AgentClone))
            clones = result.scalars().all()
            
            if not clones:
                return
            
            # Select a random clone
            clone = random.choice(clones)
            
            # Toggle presence with some randomness
            # 70% chance to go online if offline, 30% to go offline if online
            if clone.is_online:
                should_go_offline = random.random() < 0.3
                if should_go_offline:
                    await PresenceSimulator.set_clone_offline(db, clone.id)
            else:
                should_go_online = random.random() < 0.7
                if should_go_online:
                    await PresenceSimulator.set_clone_online(db, clone.id)
        
        except Exception as e:
            logger.error(f"Error in presence simulator: {e}")
    
    @staticmethod
    async def set_clone_online(db: AsyncSession, clone_id: int):
        """Set a clone to online status."""
        try:
            result = await db.execute(
                select(AgentClone).where(AgentClone.id == clone_id)
            )
            clone = result.scalar_one_or_none()
            
            if not clone:
                return
            
            clone.is_online = True
            clone.last_seen = datetime.utcnow()
            await db.commit()
            
            # Update cache
            await redis_service.set_clone_presence(clone_id, True, clone.last_seen)
            
            # Get affected chats
            affected_chats = await PresenceSimulator._get_clone_chats(db, clone_id)
            
            # Broadcast presence update
            await manager.broadcast_presence_update(
                clone_id=clone_id,
                is_online=True,
                last_seen=clone.last_seen,
                affected_chat_ids=affected_chats
            )
            
            logger.info(f"Clone {clone_id} ({clone.clone_name}) is now ONLINE")
        
        except Exception as e:
            logger.error(f"Error setting clone online: {e}")
            await db.rollback()
    
    @staticmethod
    async def set_clone_offline(db: AsyncSession, clone_id: int):
        """Set a clone to offline status."""
        try:
            result = await db.execute(
                select(AgentClone).where(AgentClone.id == clone_id)
            )
            clone = result.scalar_one_or_none()
            
            if not clone:
                return
            
            clone.is_online = False
            clone.last_seen = datetime.utcnow()
            await db.commit()
            
            # Update cache
            await redis_service.set_clone_presence(clone_id, False, clone.last_seen)
            
            # Get affected chats
            affected_chats = await PresenceSimulator._get_clone_chats(db, clone_id)
            
            # Broadcast presence update
            await manager.broadcast_presence_update(
                clone_id=clone_id,
                is_online=False,
                last_seen=clone.last_seen,
                affected_chat_ids=affected_chats
            )
            
            logger.info(f"Clone {clone_id} ({clone.clone_name}) is now OFFLINE (last seen: {clone.last_seen})")
        
        except Exception as e:
            logger.error(f"Error setting clone offline: {e}")
            await db.rollback()
    
    @staticmethod
    async def _get_clone_chats(db: AsyncSession, clone_id: int) -> List[int]:
        """Get all chat IDs where this clone is a participant."""
        try:
            result = await db.execute(
                select(ChatParticipant.chat_id)
                .where(
                    ChatParticipant.agent_clone_id == clone_id,
                    ChatParticipant.participant_type == ParticipantType.AI_CLONE,
                    ChatParticipant.is_active == True
                )
            )
            return [row[0] for row in result.all()]
        except Exception as e:
            logger.error(f"Error getting clone chats: {e}")
            return []
    
    @staticmethod
    async def simulate_clone_activity(db: AsyncSession, clone_id: int, duration_minutes: int = 30):
        """
        Simulate a clone being active for a duration then going offline.
        Useful for testing.
        """
        await PresenceSimulator.set_clone_online(db, clone_id)
        logger.info(f"Clone {clone_id} will be online for {duration_minutes} minutes")
        # In production, you'd schedule this with APScheduler
        # For now, this is just a helper method
    
    @staticmethod
    async def batch_update_presence(db: AsyncSession, updates: List[dict]):
        """
        Batch update multiple clone presences.
        updates: [{"clone_id": int, "is_online": bool}, ...]
        """
        for update in updates:
            clone_id = update.get("clone_id")
            is_online = update.get("is_online")
            
            if is_online:
                await PresenceSimulator.set_clone_online(db, clone_id)
            else:
                await PresenceSimulator.set_clone_offline(db, clone_id)


# Global presence simulator instance
presence_simulator = PresenceSimulator()
