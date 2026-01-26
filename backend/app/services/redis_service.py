"""Redis service for caching presence and recent messages."""
import json
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import redis.asyncio as redis
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class RedisService:
    """
    Redis service for caching presence status and recent messages.
    Provides fast access to frequently accessed data.
    """
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.enabled = False
    
    async def connect(self):
        """Connect to Redis if configured."""
        try:
            if hasattr(settings, 'REDIS_URL') and settings.REDIS_URL:
                self.redis_client = await redis.from_url(
                    settings.REDIS_URL,
                    encoding="utf-8",
                    decode_responses=True,
                    max_connections=20,
                )
                # Test connection
                await self.redis_client.ping()
                self.enabled = True
                logger.info("Redis connection established")
            else:
                logger.info("Redis not configured, caching disabled")
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}. Running without cache.")
            self.enabled = False
    
    async def disconnect(self):
        """Disconnect from Redis."""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("Redis connection closed")
    
    # ============= Presence Management =============
    
    async def set_clone_presence(self, clone_id: int, is_online: bool, last_seen: datetime):
        """Cache clone presence status."""
        if not self.enabled:
            return
        
        try:
            key = f"presence:clone:{clone_id}"
            data = {
                "is_online": is_online,
                "last_seen": last_seen.isoformat(),
            }
            # Set with 1 hour TTL
            await self.redis_client.setex(
                key,
                timedelta(hours=1),
                json.dumps(data)
            )
        except Exception as e:
            logger.error(f"Error setting clone presence in Redis: {e}")
    
    async def get_clone_presence(self, clone_id: int) -> Optional[Dict[str, Any]]:
        """Get cached clone presence status."""
        if not self.enabled:
            return None
        
        try:
            key = f"presence:clone:{clone_id}"
            data = await self.redis_client.get(key)
            if data:
                parsed = json.loads(data)
                parsed["last_seen"] = datetime.fromisoformat(parsed["last_seen"])
                return parsed
        except Exception as e:
            logger.error(f"Error getting clone presence from Redis: {e}")
        
        return None
    
    async def delete_clone_presence(self, clone_id: int):
        """Remove clone presence from cache."""
        if not self.enabled:
            return
        
        try:
            key = f"presence:clone:{clone_id}"
            await self.redis_client.delete(key)
        except Exception as e:
            logger.error(f"Error deleting clone presence from Redis: {e}")
    
    # ============= Recent Messages Cache =============
    
    async def cache_recent_messages(self, chat_id: int, messages: List[Dict[str, Any]], ttl_seconds: int = 300):
        """Cache recent messages for a chat (5 min default TTL)."""
        if not self.enabled:
            return
        
        try:
            key = f"messages:chat:{chat_id}:recent"
            await self.redis_client.setex(
                key,
                timedelta(seconds=ttl_seconds),
                json.dumps(messages, default=str)
            )
        except Exception as e:
            logger.error(f"Error caching messages in Redis: {e}")
    
    async def get_cached_messages(self, chat_id: int) -> Optional[List[Dict[str, Any]]]:
        """Get cached recent messages for a chat."""
        if not self.enabled:
            return None
        
        try:
            key = f"messages:chat:{chat_id}:recent"
            data = await self.redis_client.get(key)
            if data:
                return json.loads(data)
        except Exception as e:
            logger.error(f"Error getting cached messages from Redis: {e}")
        
        return None
    
    async def invalidate_chat_cache(self, chat_id: int):
        """Invalidate cached messages for a chat."""
        if not self.enabled:
            return
        
        try:
            key = f"messages:chat:{chat_id}:recent"
            await self.redis_client.delete(key)
        except Exception as e:
            logger.error(f"Error invalidating chat cache in Redis: {e}")
    
    # ============= Active Connections Tracking =============
    
    async def add_active_connection(self, user_id: int, connection_id: str):
        """Track active WebSocket connection."""
        if not self.enabled:
            return
        
        try:
            key = f"connections:user:{user_id}"
            await self.redis_client.sadd(key, connection_id)
            await self.redis_client.expire(key, timedelta(hours=24))
        except Exception as e:
            logger.error(f"Error adding active connection in Redis: {e}")
    
    async def remove_active_connection(self, user_id: int, connection_id: str):
        """Remove active WebSocket connection."""
        if not self.enabled:
            return
        
        try:
            key = f"connections:user:{user_id}"
            await self.redis_client.srem(key, connection_id)
        except Exception as e:
            logger.error(f"Error removing active connection in Redis: {e}")
    
    async def get_active_connections(self, user_id: int) -> List[str]:
        """Get all active connections for a user."""
        if not self.enabled:
            return []
        
        try:
            key = f"connections:user:{user_id}"
            connections = await self.redis_client.smembers(key)
            return list(connections) if connections else []
        except Exception as e:
            logger.error(f"Error getting active connections from Redis: {e}")
            return []


# Global Redis service instance
redis_service = RedisService()
