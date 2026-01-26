"""WebSocket endpoint for real-time chat."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import json
from typing import Optional

from app.db.session import get_db
from app.models.user import User
from app.models.chat_participant import ChatParticipant
from app.services.websocket_manager import manager
from app.core.security import get_current_user_ws
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(...),
):
    """
    WebSocket endpoint for real-time chat communication.
    
    Clients should connect with their JWT token as a query parameter.
    Once connected, they can:
    - Subscribe to chat rooms
    - Receive real-time messages
    - Receive presence updates
    - Send typing indicators
    
    Message format:
    {
        "action": "subscribe" | "unsubscribe" | "typing",
        "chat_id": int,
        "data": {...}
    }
    """
    # Authenticate user
    try:
        from app.core.security import decode_access_token
        payload = decode_access_token(token)
        user_id = int(payload.get("sub"))
    except Exception as e:
        logger.error(f"WebSocket authentication failed: {e}")
        await websocket.close(code=1008, reason="Authentication failed")
        return
    
    # Connect
    await manager.connect(websocket, user_id)
    logger.info(f"WebSocket connected for user {user_id}")
    
    try:
        # Send connection confirmation
        await websocket.send_json({
            "type": "connected",
            "data": {
                "user_id": user_id,
                "message": "WebSocket connection established"
            }
        })
        
        # Listen for messages
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                action = message.get("action")
                chat_id = message.get("chat_id")
                
                if action == "subscribe" and chat_id:
                    # Verify user is participant in this chat
                    from app.db.session import AsyncSessionLocal
                    async with AsyncSessionLocal() as db:
                        result = await db.execute(
                            select(ChatParticipant).where(
                                and_(
                                    ChatParticipant.chat_id == chat_id,
                                    ChatParticipant.user_id == user_id,
                                    ChatParticipant.is_active == True,
                                )
                            )
                        )
                        participant = result.scalar_one_or_none()
                        
                        if participant:
                            manager.subscribe_to_chat(user_id, chat_id)
                            await websocket.send_json({
                                "type": "subscribed",
                                "data": {"chat_id": chat_id}
                            })
                            logger.debug(f"User {user_id} subscribed to chat {chat_id}")
                        else:
                            await websocket.send_json({
                                "type": "error",
                                "data": {"message": "Not a participant in this chat"}
                            })
                
                elif action == "unsubscribe" and chat_id:
                    manager.unsubscribe_from_chat(user_id, chat_id)
                    await websocket.send_json({
                        "type": "unsubscribed",
                        "data": {"chat_id": chat_id}
                    })
                    logger.debug(f"User {user_id} unsubscribed from chat {chat_id}")
                
                elif action == "typing" and chat_id:
                    is_typing = message.get("data", {}).get("is_typing", False)
                    await manager.broadcast_typing_indicator(chat_id, user_id, is_typing)
                
                elif action == "ping":
                    # Heartbeat
                    await websocket.send_json({
                        "type": "pong",
                        "data": {}
                    })
                
                else:
                    await websocket.send_json({
                        "type": "error",
                        "data": {"message": "Unknown action or missing chat_id"}
                    })
            
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "data": {"message": "Invalid JSON"}
                })
            except Exception as e:
                logger.error(f"Error processing WebSocket message: {e}")
                await websocket.send_json({
                    "type": "error",
                    "data": {"message": "Internal error"}
                })
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
    finally:
        manager.disconnect(websocket, user_id)
