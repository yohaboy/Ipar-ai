"""WebSocket endpoint for real-time chat."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy import select, and_
import json

from app.services.enhanced_websocket_manager import enhanced_manager as manager
from app.core.logging import get_logger
from app.models.chat import Chat

logger = get_logger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(...),
):
    """
    WebSocket endpoint for real-time chat communication.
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
                    try:
                        chat_id = int(chat_id)
                    except (ValueError, TypeError):
                        await websocket.send_json({"type": "error", "data": {"message": "Invalid chat_id"}})
                        continue

                    # Verify user is owner of this chat
                    from app.db.session import AsyncSessionLocal
                    async with AsyncSessionLocal() as db:
                        result = await db.execute(
                            select(Chat).where(
                                and_(
                                    Chat.id == chat_id,
                                    Chat.user_id == user_id,
                                    Chat.is_active == True,
                                )
                            )
                        )
                        chat = result.scalar_one_or_none()
                        
                        if chat:
                            await manager.subscribe_to_chat(user_id, chat_id)
                            await websocket.send_json({
                                "type": "subscribed",
                                "data": {"chat_id": chat_id}
                            })
                            logger.info(f"User {user_id} successfully subscribed to chat {chat_id}")
                        else:
                            await websocket.send_json({
                                "type": "error",
                                "data": {"message": "Access denied or chat inactive"}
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
            
            except WebSocketDisconnect:
                # Standard disconnect, let the outer block handle it
                raise
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "data": {"message": "Invalid JSON"}
                })
            except Exception as e:
                logger.error(f"Error processing WebSocket message: {e}")
                try:
                    await websocket.send_json({
                        "type": "error",
                        "data": {"message": "Internal error"}
                    })
                except:
                    pass
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
    finally:
        await manager.disconnect(websocket, user_id)
