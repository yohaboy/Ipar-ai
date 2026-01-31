"""Simplified API endpoints for agents management."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from datetime import datetime

from app.db.session import get_db
from app.models.user import User
from app.models.agent import Agent, GroupPersonalityType
from app.schemas.chat_schemas import (
    AgentResponse,
)
from app.core.security import get_current_user
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("/templates", response_model=List[AgentResponse])
async def list_agent_templates(
    db: AsyncSession = Depends(get_db),
):
    """List agents available as templates for registration/selection."""
    # Group agents serve as templates for personal agents
    result = await db.execute(select(Agent).where(Agent.is_group_agent == True))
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
    """List agents that belong specifically to the current user."""
    query = (
        select(Agent)
        .where(Agent.owner_user_id == current_user.id)
    )
    result = await db.execute(query)
    return result.scalars().all()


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
    Get human-readable presence status for an agent.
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
