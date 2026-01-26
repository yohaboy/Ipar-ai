"""API endpoints for AI agents and clones management."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.db.session import get_db
from app.models.user import User
from app.models.agent import Agent
from app.models.agent_clone import AgentClone
from app.schemas.chat_schemas import (
    AgentCreate,
    AgentUpdate,
    AgentResponse,
    AgentCloneCreate,
    AgentCloneUpdate,
    AgentCloneResponse,
    AgentCloneWithAgent,
    PresenceUpdate,
)
from app.core.security import get_current_user
from app.services.presence_simulator import presence_simulator
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/agents", tags=["agents"])


# ============= Base Agent Endpoints =============

@router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    agent_data: AgentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new base AI agent.
    Only authenticated users can create agents.
    """
    agent = Agent(**agent_data.model_dump())
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    
    logger.info(f"User {current_user.id} created agent {agent.id}: {agent.name}")
    return agent


@router.get("", response_model=List[AgentResponse])
async def list_agents(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List all available base AI agents.
    """
    result = await db.execute(
        select(Agent)
        .offset(skip)
        .limit(limit)
    )
    agents = result.scalars().all()
    return agents


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific base AI agent by ID.
    """
    result = await db.execute(
        select(Agent).where(Agent.id == agent_id)
    )
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    return agent


@router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: int,
    agent_data: AgentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a base AI agent.
    """
    result = await db.execute(
        select(Agent).where(Agent.id == agent_id)
    )
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    # Update fields
    update_data = agent_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(agent, field, value)
    
    await db.commit()
    await db.refresh(agent)
    
    logger.info(f"User {current_user.id} updated agent {agent.id}")
    return agent


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a base AI agent and all its clones.
    """
    result = await db.execute(
        select(Agent).where(Agent.id == agent_id)
    )
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    await db.delete(agent)
    await db.commit()
    
    logger.info(f"User {current_user.id} deleted agent {agent.id}")


# ============= Agent Clone Endpoints =============

@router.post("/{agent_id}/clones", response_model=AgentCloneResponse, status_code=status.HTTP_201_CREATED)
async def create_agent_clone(
    agent_id: int,
    clone_data: AgentCloneCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new clone of a base AI agent.
    Each clone is an independent instance with its own presence status.
    """
    # Verify base agent exists
    result = await db.execute(
        select(Agent).where(Agent.id == agent_id)
    )
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Base agent not found"
        )
    
    # Create clone
    clone = AgentClone(
        base_agent_id=agent_id,
        **clone_data.model_dump()
    )
    db.add(clone)
    await db.commit()
    await db.refresh(clone)
    
    logger.info(f"User {current_user.id} created clone {clone.id} of agent {agent_id}")
    return clone


@router.get("/{agent_id}/clones", response_model=List[AgentCloneResponse])
async def list_agent_clones(
    agent_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List all clones of a specific base agent.
    """
    result = await db.execute(
        select(AgentClone).where(AgentClone.base_agent_id == agent_id)
    )
    clones = result.scalars().all()
    return clones


@router.get("/clones/{clone_id}", response_model=AgentCloneWithAgent)
async def get_agent_clone(
    clone_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific agent clone with its base agent info.
    """
    result = await db.execute(
        select(AgentClone).where(AgentClone.id == clone_id)
    )
    clone = result.scalar_one_or_none()
    
    if not clone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clone not found"
        )
    
    # Load base agent
    await db.refresh(clone, ["base_agent"])
    
    return clone


@router.patch("/clones/{clone_id}", response_model=AgentCloneResponse)
async def update_agent_clone(
    clone_id: int,
    clone_data: AgentCloneUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update an agent clone's properties.
    """
    result = await db.execute(
        select(AgentClone).where(AgentClone.id == clone_id)
    )
    clone = result.scalar_one_or_none()
    
    if not clone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clone not found"
        )
    
    # Update fields
    update_data = clone_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(clone, field, value)
    
    await db.commit()
    await db.refresh(clone)
    
    logger.info(f"User {current_user.id} updated clone {clone.id}")
    return clone


@router.patch("/clones/{clone_id}/presence", response_model=AgentCloneResponse)
async def update_clone_presence(
    clone_id: int,
    presence_data: PresenceUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update an agent clone's online/offline status.
    This triggers real-time presence notifications to all relevant chats.
    """
    if presence_data.is_online:
        await presence_simulator.set_clone_online(db, clone_id)
    else:
        await presence_simulator.set_clone_offline(db, clone_id)
    
    # Fetch updated clone
    result = await db.execute(
        select(AgentClone).where(AgentClone.id == clone_id)
    )
    clone = result.scalar_one_or_none()
    
    if not clone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clone not found"
        )
    
    return clone


@router.delete("/clones/{clone_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent_clone(
    clone_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete an agent clone.
    """
    result = await db.execute(
        select(AgentClone).where(AgentClone.id == clone_id)
    )
    clone = result.scalar_one_or_none()
    
    if not clone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clone not found"
        )
    
    await db.delete(clone)
    await db.commit()
    
    logger.info(f"User {current_user.id} deleted clone {clone_id}")
