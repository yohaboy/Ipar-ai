"""WebSocket connection manager for real-time chat."""
from typing import Dict, Set, List
from fastapi import WebSocket
import json
from datetime import datetime
from app.core.logging import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time chat.
    Handles connection lifecycle, message broadcasting, and presence updates.
    """
    
    def __init__(self):
        # Active connections: {user_id: Set[WebSocket]}
        self.active_connections: Dict[int, Set[WebSocket]] = {}
        
        # Chat room subscriptions: {chat_id: Set[user_id]}
        self.chat_subscriptions: Dict[int, Set[int]] = {}
        
        # User to chat mapping: {user_id: Set[chat_id]}
        self.user_chats: Dict[int, Set[int]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: int):
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        
        self.active_connections[user_id].add(websocket)
        logger.info(f"User {user_id} connected. Total connections: {len(self.active_connections[user_id])}")
    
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
    
    def subscribe_to_chat(self, user_id: int, chat_id: int):
        """Subscribe a user to a chat room."""
        if chat_id not in self.chat_subscriptions:
            self.chat_subscriptions[chat_id] = set()
        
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
        """Send a message to a specific user (all their connections)."""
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
        """Broadcast a message to all users in a chat room."""
        if chat_id not in self.chat_subscriptions:
            return
        
        for user_id in self.chat_subscriptions[chat_id]:
            if exclude_user_id and user_id == exclude_user_id:
                continue
            
            await self.send_personal_message(message, user_id)
    
    async def broadcast_presence_update(self, clone_id: int, is_online: bool, last_seen: datetime, affected_chat_ids: List[int]):
        """Broadcast presence update to all relevant chat rooms."""
        message = {
            "type": "presence",
            "data": {
                "clone_id": clone_id,
                "is_online": is_online,
                "last_seen": last_seen.isoformat(),
            }
        }
        
        for chat_id in affected_chat_ids:
            await self.broadcast_to_chat(message, chat_id)
    
    async def broadcast_typing_indicator(self, chat_id: int, user_id: int, is_typing: bool):
        """Broadcast typing indicator to chat room."""
        message = {
            "type": "typing",
            "data": {
                "chat_id": chat_id,
                "user_id": user_id,
                "is_typing": is_typing,
            }
        }
        
        await self.broadcast_to_chat(message, chat_id, exclude_user_id=user_id)
    
    def get_online_users(self) -> List[int]:
        """Get list of currently online user IDs."""
        return list(self.active_connections.keys())
    
    def is_user_online(self, user_id: int) -> bool:
        """Check if a user has any active connections."""
        return user_id in self.active_connections and len(self.active_connections[user_id]) > 0


# Global connection manager instance
manager = ConnectionManager()
