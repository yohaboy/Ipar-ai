"""
Enhanced WebSocket connection manager with Redis Pub/Sub for horizontal scaling.
Enforces event-driven invariants and delivery deduplication.
"""
from typing import Dict, Set, List, Optional, Any
from fastapi import WebSocket
from fastapi.encoders import jsonable_encoder
import json
import asyncio
from datetime import datetime
from app.core.logging import get_logger
from app.services.redis_pubsub import pubsub_manager

logger = get_logger(__name__)


class EnhancedConnectionManager:
    """
    Manages WebSocket connections with a focus on event-driven delivery and
    duplicate prevention.
    """
    
    def __init__(self):
        # Active connections: {user_id: Set[WebSocket]}
        self.active_connections: Dict[int, Set[WebSocket]] = {}
        
        # Chat subscriptions: {chat_id: Set[user_id]}
        self.chat_subscriptions: Dict[int, Set[int]] = {}
        
        # User to chat mapping: {user_id: Set[chat_id]}
        self.user_chats: Dict[int, Set[int]] = {}
        
        # Delivery Tracker: {chat_id: last_delivered_message_id}
        # Prevents redundant broadcasts of the same state
        self.last_delivered_message_id: Dict[int, Any] = {}
        
        # Typing States: {(chat_id, user_id): is_typing}
        # Ensures signals are only sent on state transition
        self.typing_states: Dict[tuple, bool] = {}
        
        self._pubsub_initialized = False

    async def initialize_pubsub(self):
        """Initialize Redis Pub/Sub handlers (call once at startup)."""
        if self._pubsub_initialized:
            return
        logger.info("WebSocket Event Delivery System Active.")
        self._pubsub_initialized = True
    
    async def connect(self, websocket: WebSocket, user_id: int):
        """Accept connection and register user."""
        await websocket.accept()
        user_id = int(user_id)
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        
        self.active_connections[user_id].add(websocket)
        logger.debug(f"User {user_id} link established.")
        
        # Important: No broadcast on connect.
        # Missed messages are handled via explicit re-sync on the frontend.
    
    async def disconnect(self, websocket: WebSocket, user_id: int):
        """
        Remove connection and cleanup in-memory state.
        Mobile-First: Automatically reconciles typing states if user disappears.
        """
        user_id = int(user_id)
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            
            # If this was the user's last connection, cleanup all state
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
                
                # RECONCILE TYPING: If user was typing, notify participants they stopped
                # This handles mobile apps getting killed or losing network
                keys_to_del = [k for k in self.typing_states.keys() if k[1] == user_id]
                for k in keys_to_del:
                    chat_id = k[0]
                    if self.typing_states[k] is True:
                         # Send the "Stopped" signal to the room
                         await self.broadcast_typing_indicator(chat_id, user_id, False)
                    del self.typing_states[k]

                # Cleanup subscriptions
                if user_id in self.user_chats:
                    for chat_id in self.user_chats[user_id]:
                        if chat_id in self.chat_subscriptions:
                            self.chat_subscriptions[chat_id].discard(user_id)
                    del self.user_chats[user_id]
        
        logger.debug(f"User {user_id} link severed. State reconciled.")


    async def subscribe_to_chat(self, user_id: int, chat_id: int):
        """Subscribe user to targeted chat events."""
        user_id, chat_id = int(user_id), int(chat_id)
        
        if chat_id not in self.chat_subscriptions:
            self.chat_subscriptions[chat_id] = set()
            # Link to Redis for cross-instance events
            from functools import partial
            await pubsub_manager.subscribe_to_chat(
                chat_id, 
                partial(self._handle_chat_broadcast, chat_id)
            )
        
        self.chat_subscriptions[chat_id].add(user_id)
        if user_id not in self.user_chats:
            self.user_chats[user_id] = set()
        self.user_chats[user_id].add(chat_id)
        logger.info(f"Targeted event-stream opened for User {user_id} -> Chat {chat_id}")

    async def broadcast_to_chat(self, payload: dict, chat_id: int, exclude_user_id: int = None):
        """
        Primary entry point for broadcasting domain events.
        Enforces 1-event-1-broadcast invariant.
        """
        chat_id = int(chat_id)
        event_type = payload.get('type')
        data = payload.get('data', {})
        
        # 1. Deduplication for Message Events
        if event_type == 'message':
            msg_id = data.get('id')
            if msg_id and self.last_delivered_message_id.get(chat_id) == msg_id:
                # Deduplication hit: Skip redundant broadcast
                return
            self.last_delivered_message_id[chat_id] = msg_id

        # 2. Log ONLY when an actual event-triggered broadcast occurs
        # Exclude high-frequency typing logs unless debug is explicitly needed
        if event_type != 'typing':
            logger.info(f"Broadcasting Event [{event_type}] to Chat {chat_id}")
        
        # 3. Create immutable copy for delivery
        safe_payload = jsonable_encoder(payload)
        
        # 4. Global Delivery (Redis)
        await pubsub_manager.publish_chat_message(chat_id, safe_payload)
        
        # 5. Local Delivery
        await self._deliver_locally(chat_id, safe_payload, exclude_user_id)

    async def _deliver_locally(self, chat_id: int, payload: dict, exclude_user_id: int = None):
        """Deliver to subscribers on this specific instance."""
        if chat_id not in self.chat_subscriptions:
            return
            
        for user_id in self.chat_subscriptions[chat_id]:
            if exclude_user_id and user_id == exclude_user_id:
                continue
            await self._send_to_user(payload, user_id)

    async def _send_to_user(self, payload: dict, user_id: int):
        """Send payload to all active sockets for a user."""
        if user_id in self.active_connections:
            for socket in list(self.active_connections[user_id]):
                try:
                    await socket.send_json(payload)
                except Exception:
                    # Connection likely stale, disconnect will handle it
                    self.active_connections[user_id].discard(socket)

    async def _handle_chat_broadcast(self, chat_id: int, payload: dict):
        """Handler for events arriving from Redis Pub/Sub."""
        # This instance hears a Redis event. Deliver to local subscribers.
        await self._deliver_locally(chat_id, payload)

    async def broadcast_typing_indicator(self, chat_id: int, user_id: int, is_typing: bool):
        """Targeted transient event: Typing status with state-transition guard."""
        chat_id, user_id = int(chat_id), int(user_id)
        current_state = self.typing_states.get((chat_id, user_id), False)
        
        # Only broadcast if state is actually changing (false -> true or true -> false)
        if is_typing == current_state:
            return
            
        self.typing_states[(chat_id, user_id)] = is_typing
        
        payload = {
            "type": "typing",
            "data": {
                "chat_id": chat_id,
                "user_id": user_id,
                "is_typing": is_typing,
            }
        }
        await self.broadcast_to_chat(payload, chat_id, exclude_user_id=user_id)

    def is_user_online(self, user_id: int) -> bool:
        return user_id in self.active_connections


# Initialized singleton for application scope
enhanced_manager = EnhancedConnectionManager()
