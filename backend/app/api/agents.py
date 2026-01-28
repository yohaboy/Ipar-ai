"""Simplified API endpoints for agents management."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.db.session import get_db
from app.models.user import User
from app.models.agent import Agent
from app.models.user_agent import UserAgent
from app.schemas.chat_schemas import (
    AgentResponse,
)
from app.core.security import get_current_user
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("/starters", response_model=List[AgentResponse])
async def list_starter_agents(
    db: AsyncSession = Depends(get_db),
):
    """List agents available for selection during registration."""
    result = await db.execute(select(Agent).where(Agent.is_starter == True))
    return result.scalars().all()


@router.get("", response_model=List[AgentResponse])
async def list_all_agents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all agents in the system."""
    result = await db.execute(select(Agent))
    return result.scalars().all()


@router.get("/my", response_model=List[AgentResponse])
async def list_my_agents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List agents that the current user has added to their collection."""
    query = (
        select(Agent)
        .join(UserAgent)
        .where(UserAgent.user_id == current_user.id)
    )
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/my", response_model=AgentResponse)
async def add_agent_to_my_collection(
    agent_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add an agent to the user's collection from the general pool."""
    # Check if already added
    result = await db.execute(
        select(UserAgent).where(UserAgent.user_id == current_user.id, UserAgent.agent_id == agent_id)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Agent already in your collection")
        
    # Verify agent exists
    agent_result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = agent_result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
        
    db.add(UserAgent(user_id=current_user.id, agent_id=agent_id))
    await db.commit()
    await db.refresh(agent)
    
    return agent


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific agent's details."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
        
    return agent


@router.get("/{agent_id}/presence")
async def get_agent_presence(
    agent_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get perfect last-seen/online status for an agent.
    Returns structured data for the frontend to show Telegram-style status.
    """
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    if agent.is_online:
        return {
            "is_online": True,
            "status_text": "Online",
            "last_seen": agent.last_seen
        }
    
    # Calculate human-readable last seen
    from datetime import datetime
    time_diff = datetime.utcnow() - agent.last_seen
    
    if time_diff.total_seconds() < 60:
        status_text = "Last seen just now"
    elif time_diff.total_seconds() < 3600:
        minutes = int(time_diff.total_seconds() / 60)
        status_text = f"Last seen {minutes} minute{'s' if minutes > 1 else ''} ago"
    elif time_diff.total_seconds() < 86400:
        hours = int(time_diff.total_seconds() / 3600)
        status_text = f"Last seen {hours} hour{'s' if hours > 1 else ''} ago"
    else:
        days = int(time_diff.total_seconds() / 86400)
        status_text = f"Last seen {days} day{'s' if days > 1 else ''} ago"
        
    return {
        "is_online": False,
        "status_text": status_text,
        "last_seen": agent.last_seen
    }


@router.patch("/{agent_id}/presence")
async def update_agent_presence(
    agent_id: int,
    is_online: bool,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update agent online/offline status.
    
    When an agent comes online, triggers intelligent catch-up:
    - Reviews missed messages
    - Decides whether to respond based on context
    - Avoids spamming with delayed responses
    """
    from app.services.agent_offline_catchup import offline_catchup_service
    from app.services.enhanced_websocket_manager import enhanced_manager
    from app.models.chat_participant import ChatParticipant
    from sqlalchemy.orm import selectinload
    from datetime import datetime
    
    # Get agent
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Verify user owns this agent
    ownership = await db.execute(
        select(UserAgent).where(
            UserAgent.user_id == current_user.id,
            UserAgent.agent_id == agent_id
        )
    )
    if not ownership.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="You don't own this agent")
    
    previous_status = agent.is_online
    
    # Update status
    agent.is_online = is_online
    if not is_online:
        agent.last_seen = datetime.utcnow()
    
    await db.commit()
    await db.refresh(agent)
    
    # Broadcast presence change to all chats where agent is a participant
    query = (
        select(ChatParticipant)
        .where(ChatParticipant.agent_id == agent_id)
        .options(selectinload(ChatParticipant.chat))
    )
    result = await db.execute(query)
    participants = result.scalars().all()
    
    for participant in participants:
        await enhanced_manager.broadcast_to_chat(
            {
                "type": "presence",
                "data": {
                    "agent_id": agent.id,
                    "agent_name": agent.name,
                    "is_online": agent.is_online,
                    "last_seen": agent.last_seen.isoformat() if agent.last_seen else None
                }
            },
            participant.chat_id
        )
    
    # Handle catch-up if agent just came online
    catchup_stats = None
    if is_online and not previous_status:
        logger.info(f"Agent {agent.name} coming online, initiating catch-up")
        
        try:
            catchup_stats = await offline_catchup_service.handle_agent_reconnection(
                db,
                agent
            )
            logger.info(f"Catch-up complete for {agent.name}: {catchup_stats}")
        except Exception as e:
            logger.error(f"Error during catch-up for agent {agent.name}: {e}", exc_info=True)
    
    return {
        "agent_id": agent.id,
        "agent_name": agent.name,
        "is_online": agent.is_online,
        "last_seen": agent.last_seen,
        "previous_status": previous_status,
        "catchup_stats": catchup_stats
    }

