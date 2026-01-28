"""
Redis Pub/Sub service for cross-instance message broadcasting.
Enables horizontal scaling of FastAPI instances.
"""
import json
import asyncio
from typing import Callable, Dict, Any, Optional
import redis.asyncio as redis
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class RedisPubSubManager:
    """
    Manages Redis Pub/Sub for broadcasting messages across multiple FastAPI instances.
    Strictly event-driven subscription management.
    """
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.pubsub: Optional[redis.client.PubSub] = None
        self.enabled = False
        self.subscriptions: Dict[str, Callable] = {}
        self.listener_task: Optional[asyncio.Task] = None
        self.instance_id = getattr(settings, 'INSTANCE_ID', 'default')
    
    async def connect(self):
        """Initialize Redis connection and pub/sub."""
        try:
            if hasattr(settings, 'REDIS_URL') and settings.REDIS_URL:
                self.redis_client = await redis.from_url(
                    settings.REDIS_URL,
                    encoding="utf-8",
                    decode_responses=True,
                    max_connections=50,
                )
                await self.redis_client.ping()
                
                # Create pub/sub instance
                self.pubsub = self.redis_client.pubsub()
                self.enabled = True
                logger.info(f"Redis link established on instance {self.instance_id}")
                
                # Start listening for messages
                self.listener_task = asyncio.create_task(self._message_listener())
            else:
                logger.warning("Redis link missing, broadcasting disabled.")
        except Exception as e:
            logger.error(f"Redis Pub/Sub link failure: {e}")
            self.enabled = False
    
    async def disconnect(self):
        """Disconnect from Redis pub/sub."""
        if self.listener_task:
            self.listener_task.cancel()
            try:
                await self.listener_task
            except asyncio.CancelledError:
                pass
        
        if self.pubsub:
            await self.pubsub.unsubscribe()
            await self.pubsub.close()
        
        if self.redis_client:
            await self.redis_client.close()
        
        logger.info("Redis link terminated.")
    
    async def subscribe(self, channel: str, handler: Callable[[Dict[str, Any]], None]):
        """Subscribe to a specific event channel."""
        if not self.enabled:
            return
        
        try:
            await self.pubsub.subscribe(channel)
            self.subscriptions[channel] = handler
            logger.debug(f"Subscribed to channel: {channel}")
        except Exception as e:
            logger.error(f"Error subscribing to {channel}: {e}")
    
    async def unsubscribe(self, channel: str):
        """Unsubscribe from a channel."""
        if not self.enabled:
            return
        
        try:
            await self.pubsub.unsubscribe(channel)
            if channel in self.subscriptions:
                del self.subscriptions[channel]
            logger.debug(f"Unsubscribed from channel: {channel}")
        except Exception as e:
            logger.error(f"Error unsubscribing from {channel}: {e}")
    
    async def publish(self, channel: str, message: Dict[str, Any]):
        """Publish an event payload."""
        if not self.enabled:
            return
        
        try:
            # Metadata for instance isolation
            message['_instance_id'] = self.instance_id
            payload = json.dumps(message, default=str)
            await self.redis_client.publish(channel, payload)
        except Exception as e:
            logger.error(f"Error publishing to {channel}: {e}")
    
    async def _message_listener(self):
        """Infinite listener for cross-instance domain events."""
        logger.info("Redis Event Listener Active.")
        
        try:
            async for message in self.pubsub.listen():
                if message['type'] == 'message':
                    channel = message['channel']
                    try:
                        parsed_data = json.loads(message['data'])
                        
                        # Invariant: Never deliver a message back to its own origin instance
                        if parsed_data.get('_instance_id') == self.instance_id:
                            continue
                        
                        # Deliver to local subscribers
                        if channel in self.subscriptions:
                            handler = self.subscriptions[channel]
                            await handler(parsed_data)
                    
                    except (json.JSONDecodeError, KeyError) as e:
                        logger.error(f"Corrupt event payload on {channel}: {e}")
                    except Exception as e:
                        logger.error(f"Event delivery error on {channel}: {e}")
        
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Redis Listener failure: {e}")
    
    # Convenience methods for domain events
    async def publish_chat_message(self, chat_id: int, message_data: Dict[str, Any]):
        await self.publish(f"chat:{chat_id}", message_data)
    
    async def subscribe_to_chat(self, chat_id: int, handler: Callable):
        await self.subscribe(f"chat:{chat_id}", handler)
    
    async def subscribe_to_typing(self, chat_id: int, handler: Callable):
        await self.subscribe(f"typing:{chat_id}", handler)


# Global pub/sub manager instance
pubsub_manager = RedisPubSubManager()
