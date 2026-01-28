"""
Enhanced WebSocket connection manager with Redis Pub/Sub for horizontal scaling.
Supports cross-instance message broadcasting.
"""
from typing import Dict, Set, List, Optional
from fastapi import WebSocket
import json
from datetime import datetime
from app.core.logging import get_logger
from app.services.redis_pubsub import pubsub_manager

logger = get_logger(__name__)


class EnhancedConnectionManager:
    """
    Manages WebSocket connections with Redis Pub/Sub support for horizontal scaling.
    Each FastAPI instance maintains its own connection registry, but messages are
    broadcast across all instances via Redis.
    """
    
    def __init__(self):
        # Active connections on THIS instance: {user_id: Set[WebSocket]}
        self.active_connections: Dict[int, Set[WebSocket]] = {}
        
        # Chat room subscriptions on THIS instance: {chat_id: Set[user_id]}
        self.chat_subscriptions: Dict[int, Set[int]] = {}
        
        # User to chat mapping: {user_id: Set[chat_id]}
        self.user_chats: Dict[int, Set[int]] = {}
        
        # Track initialization
        self._pubsub_initialized = False
    
    async def initialize_pubsub(self):
        """Initialize Redis Pub/Sub handlers (call once at startup)."""
        if self._pubsub_initialized:
            return
        
        # Subscribe to global presence channel
        await pubsub_manager.subscribe_to_presence(self._handle_presence_broadcast)
        
        logger.info("WebSocket manager initialized with Redis Pub/Sub")
        self._pubsub_initialized = True
    
    async def connect(self, websocket: WebSocket, user_id: int):
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        
        self.active_connections[user_id].add(websocket)
        logger.info(f"User {user_id} connected. Total connections: {len(self.active_connections[user_id])}")
        
        # Send queued offline messages
        await self._deliver_offline_messages(user_id, websocket)
    
    def disconnect(self, websocket: WebSocket, user_id: int):
        """Remove a WebSocket connection."""
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            
            # Clean up if no more connections
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
                
                # Remove from all chat subscriptions
                if user_id in self.user_chats:
                    for chat_id in self.user_chats[user_id]:
                        if chat_id in self.chat_subscriptions:
                            self.chat_subscriptions[chat_id].discard(user_id)
                    del self.user_chats[user_id]
        
        logger.info(f"User {user_id} disconnected")
    
    async def subscribe_to_chat(self, user_id: int, chat_id: int):
        """
        Subscribe a user to a chat room.
        Also subscribes to Redis channel for cross-instance messages.
        """
        if chat_id not in self.chat_subscriptions:
            self.chat_subscriptions[chat_id] = set()
            # Subscribe to Redis channel for this chat
            await pubsub_manager.subscribe_to_chat(
                chat_id, 
                lambda msg: self._handle_chat_broadcast(chat_id, msg)
            )
        
        self.chat_subscriptions[chat_id].add(user_id)
        
        if user_id not in self.user_chats:
            self.user_chats[user_id] = set()
        
        self.user_chats[user_id].add(chat_id)
        logger.debug(f"User {user_id} subscribed to chat {chat_id}")
    
    def unsubscribe_from_chat(self, user_id: int, chat_id: int):
        """Unsubscribe a user from a chat room."""
        if chat_id in self.chat_subscriptions:
            self.chat_subscriptions[chat_id].discard(user_id)
        
        if user_id in self.user_chats:
            self.user_chats[user_id].discard(chat_id)
        
        logger.debug(f"User {user_id} unsubscribed from chat {chat_id}")
    
    async def send_personal_message(self, message: dict, user_id: int):
        """Send a message to a specific user (all their connections on THIS instance)."""
        if user_id in self.active_connections:
            disconnected = set()
            
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending message to user {user_id}: {e}")
                    disconnected.add(connection)
            
            # Clean up disconnected connections
            for conn in disconnected:
                self.active_connections[user_id].discard(conn)
    
    async def broadcast_to_chat(self, message: dict, chat_id: int, exclude_user_id: int = None):
        """
        Broadcast a message to all users in a chat room.
        Uses Redis Pub/Sub to reach users on other instances.
        """
        # Publish to Redis for cross-instance delivery
        await pubsub_manager.publish_chat_message(chat_id, message)
        
        # Also deliver locally (for users on this instance)
        await self._deliver_to_local_chat_subscribers(chat_id, message, exclude_user_id)
    
    async def _deliver_to_local_chat_subscribers(self, chat_id: int, message: dict, exclude_user_id: int = None):
        """Deliver message to local subscribers only."""
        if chat_id not in self.chat_subscriptions:
            return
        
        for user_id in self.chat_subscriptions[chat_id]:
            if exclude_user_id and user_id == exclude_user_id:
                continue
            
            await self.send_personal_message(message, user_id)
    
    async def _handle_chat_broadcast(self, chat_id: int, message: dict):
        """
        Handler for Redis Pub/Sub chat messages.
        Delivers messages received from other instances to local subscribers.
        """
        # Extract the actual message data
        if message.get('type') == 'message':
            await self._deliver_to_local_chat_subscribers(chat_id, message)
    
    async def _handle_presence_broadcast(self, message: dict):
        """
        Handler for Redis Pub/Sub presence updates.
        Broadcasts to all relevant local connections.
        """
        if message.get('type') == 'presence':
            agent_id = message.get('agent_id')
            
            # Find all chats with this agent and broadcast to subscribers
            # This would require a lookup - for now, broadcast to all connections
            for user_id in self.active_connections.keys():
                await self.send_personal_message(message, user_id)
    
    async def broadcast_presence_update(self, agent_id: int, is_online: bool, last_seen: datetime):
        """Broadcast presence update via Redis Pub/Sub."""
        await pubsub_manager.publish_presence_update(
            agent_id=agent_id,
            is_online=is_online,
            last_seen=last_seen.isoformat()
        )
    
    async def broadcast_typing_indicator(self, chat_id: int, user_id: int, is_typing: bool):
        """Broadcast typing indicator via Redis Pub/Sub."""
        await pubsub_manager.publish_typing_indicator(chat_id, user_id, is_typing)
    
    async def send_read_receipt(self, chat_id: int, message_id: int, user_id: int):
        """Send read receipt via Redis Pub/Sub."""
        await pubsub_manager.publish_read_receipt(chat_id, message_id, user_id)
    
    async def _deliver_offline_messages(self, user_id: int, websocket: WebSocket):
        """
        Deliver queued offline messages when user reconnects.
        """
        from app.db.session import AsyncSessionLocal
        from app.models.offline_queue import OfflineMessageQueue
        from app.models.chat_message import ChatMessage
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        
        try:
            async with AsyncSessionLocal() as db:
                # Get all queued messages for this user
                query = (
                    select(OfflineMessageQueue)
                    .where(
                        OfflineMessageQueue.user_id == user_id,
                        OfflineMessageQueue.delivered == False
                    )
                    .options(selectinload(OfflineMessageQueue.message))
                    .order_by(OfflineMessageQueue.queued_at)
                )
                result = await db.execute(query)
                queued_messages = result.scalars().all()
                
                if queued_messages:
                    logger.info(f"Delivering {len(queued_messages)} offline messages to user {user_id}")
                
                for queue_item in queued_messages:
                    msg = queue_item.message
                    
                    # Format message
                    message_data = {
                        "type": "offline_message",
                        "data": {
                            "id": msg.id,
                            "chat_id": msg.chat_id,
                            "sender_type": msg.sender_type,
                            "content": msg.content,
                            "timestamp": msg.timestamp.isoformat(),
                            "reply_to_id": msg.reply_to_id
                        }
                    }
                    
                    # Send to websocket
                    await websocket.send_json(message_data)
                    
                    # Mark as delivered
                    queue_item.mark_delivered()
                
                if queued_messages:
                    await db.commit()
        
        except Exception as e:
            logger.error(f"Error delivering offline messages to user {user_id}: {e}")
    
    def get_online_users(self) -> List[int]:
        """Get list of currently online user IDs on THIS instance."""
        return list(self.active_connections.keys())
    
    def is_user_online(self, user_id: int) -> bool:
        """Check if a user has any active connections on THIS instance."""
        return user_id in self.active_connections and len(self.active_connections[user_id]) > 0
    
    def get_connection_count(self) -> int:
        """Get total number of active connections on THIS instance."""
        return sum(len(conns) for conns in self.active_connections.values())


# Global enhanced connection manager instance
enhanced_manager = EnhancedConnectionManager()
