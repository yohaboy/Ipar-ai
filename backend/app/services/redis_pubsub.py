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
    This enables horizontal scaling where each instance can send and receive messages.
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
                logger.info(f"Redis Pub/Sub connected on instance {self.instance_id}")
                
                # Start listening for messages
                self.listener_task = asyncio.create_task(self._message_listener())
            else:
                logger.warning("Redis not configured, pub/sub disabled")
        except Exception as e:
            logger.error(f"Redis Pub/Sub connection failed: {e}")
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
        
        logger.info("Redis Pub/Sub disconnected")
    
    async def subscribe(self, channel: str, handler: Callable[[Dict[str, Any]], None]):
        """
        Subscribe to a channel and register a handler for messages.
        
        Args:
            channel: Channel name (e.g., "chat:123", "presence", "typing")
            handler: Async function to call when message received
        """
        if not self.enabled:
            logger.warning(f"Cannot subscribe to {channel}: Redis not enabled")
            return
        
        try:
            await self.pubsub.subscribe(channel)
            self.subscriptions[channel] = handler
            logger.info(f"Subscribed to channel: {channel}")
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
            logger.info(f"Unsubscribed from channel: {channel}")
        except Exception as e:
            logger.error(f"Error unsubscribing from {channel}: {e}")
    
    async def publish(self, channel: str, message: Dict[str, Any]):
        """
        Publish a message to a channel.
        All instances subscribed to this channel will receive it.
        
        Args:
            channel: Channel name
            message: Message data (will be JSON serialized)
        """
        if not self.enabled:
            logger.debug(f"Redis disabled, skipping publish to {channel}")
            return
        
        try:
            # Add instance ID to track message origin
            message['_instance_id'] = self.instance_id
            message['_timestamp'] = asyncio.get_event_loop().time()
            
            payload = json.dumps(message, default=str)
            await self.redis_client.publish(channel, payload)
            
            logger.debug(f"Published to {channel}: {len(payload)} bytes")
        except Exception as e:
            logger.error(f"Error publishing to {channel}: {e}")
    
    async def _message_listener(self):
        """
        Background task that listens for pub/sub messages and dispatches to handlers.
        """
        logger.info("Redis Pub/Sub listener started")
        
        try:
            async for message in self.pubsub.listen():
                if message['type'] == 'message':
                    channel = message['channel']
                    data = message['data']
                    
                    try:
                        parsed_data = json.loads(data)
                        
                        # Skip messages from this instance (avoid echo)
                        if parsed_data.get('_instance_id') == self.instance_id:
                            continue
                        
                        # Call registered handler
                        if channel in self.subscriptions:
                            handler = self.subscriptions[channel]
                            await handler(parsed_data)
                        else:
                            logger.warning(f"No handler for channel: {channel}")
                    
                    except json.JSONDecodeError as e:
                        logger.error(f"Invalid JSON in message from {channel}: {e}")
                    except Exception as e:
                        logger.error(f"Error handling message from {channel}: {e}")
        
        except asyncio.CancelledError:
            logger.info("Redis Pub/Sub listener cancelled")
        except Exception as e:
            logger.error(f"Redis Pub/Sub listener error: {e}")
    
    # ============= Convenience Methods =============
    
    async def publish_chat_message(self, chat_id: int, message_data: Dict[str, Any]):
        """Publish a new chat message to all instances."""
        await self.publish(f"chat:{chat_id}", {
            "type": "message",
            "data": message_data
        })
    
    async def publish_presence_update(self, agent_id: int, is_online: bool, last_seen: str):
        """Publish agent presence update."""
        await self.publish("presence", {
            "type": "presence",
            "agent_id": agent_id,
            "is_online": is_online,
            "last_seen": last_seen
        })
    
    async def publish_typing_indicator(self, chat_id: int, user_id: int, is_typing: bool):
        """Publish typing indicator."""
        await self.publish(f"typing:{chat_id}", {
            "type": "typing",
            "user_id": user_id,
            "is_typing": is_typing
        })
    
    async def publish_read_receipt(self, chat_id: int, message_id: int, user_id: int):
        """Publish read receipt."""
        await self.publish(f"receipts:{chat_id}", {
            "type": "read_receipt",
            "message_id": message_id,
            "user_id": user_id
        })
    
    async def subscribe_to_chat(self, chat_id: int, handler: Callable):
        """Subscribe to all messages for a specific chat."""
        await self.subscribe(f"chat:{chat_id}", handler)
    
    async def subscribe_to_presence(self, handler: Callable):
        """Subscribe to all presence updates."""
        await self.subscribe("presence", handler)
    
    async def subscribe_to_typing(self, chat_id: int, handler: Callable):
        """Subscribe to typing indicators for a chat."""
        await self.subscribe(f"typing:{chat_id}", handler)


# Global pub/sub manager instance
pubsub_manager = RedisPubSubManager()
