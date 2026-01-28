"""
User and Agent repositories.
"""
from typing import Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.base import BaseRepository
from app.models.user import User
from app.models.agent import Agent
from app.models.user_agent import UserAgent


class UserRepository(BaseRepository[User]):
    """Repository for User model."""
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email.
        
        Args:
            email: User email
            
        Returns:
            User or None
        """
        return await self.get_by(email=email)
    
    async def get_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username.
        
        Args:
            username: Username
            
        Returns:
            User or None
        """
        return await self.get_by(username=username)
    
    async def email_exists(self, email: str) -> bool:
        """
        Check if email is already registered.
        
        Args:
            email: Email to check
            
        Returns:
            True if exists, False otherwise
        """
        return await self.exists(email=email)
    
    async def username_exists(self, username: str) -> bool:
        """
        Check if username is already taken.
        
        Args:
            username: Username to check
            
        Returns:
            True if exists, False otherwise
        """
        return await self.exists(username=username)


class AgentRepository(BaseRepository[Agent]):
    """Repository for Agent model."""
    
    async def get_by_name(self, name: str) -> Optional[Agent]:
        """
        Get agent by name.
        
        Args:
            name: Agent name
            
        Returns:
            Agent or None
        """
        return await self.get_by(name=name)
    
    async def get_online_agents(self) -> list[Agent]:
        """
        Get all online agents.
        
        Returns:
            List of online agents
        """
        return await self.get_many_by(is_online=True)
    
    async def update_presence(
        self,
        agent_id: int,
        is_online: bool
    ) -> Optional[Agent]:
        """
        Update agent online status.
        
        Args:
            agent_id: Agent ID
            is_online: Online status
            
        Returns:
            Updated agent or None
        """
        from datetime import datetime
        return await self.update(
            agent_id,
            is_online=is_online,
            last_seen=datetime.utcnow()
        )


class UserAgentRepository:
    """Repository for UserAgent relationship."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def user_owns_agent(self, user_id: int, agent_id: int) -> bool:
        """
        Check if user owns an agent.
        
        Args:
            user_id: User ID
            agent_id: Agent ID
            
        Returns:
            True if user owns agent, False otherwise
        """
        query = select(UserAgent).where(
            and_(
                UserAgent.user_id == user_id,
                UserAgent.agent_id == agent_id
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none() is not None
    
    async def get_user_agents(self, user_id: int) -> list[Agent]:
        """
        Get all agents owned by a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of agents
        """
        query = (
            select(Agent)
            .join(UserAgent)
            .where(UserAgent.user_id == user_id)
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_agent(self, agent_id: int) -> Optional[Agent]:
        """
        Get agent by ID.
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Agent or None
        """
        query = select(Agent).where(Agent.id == agent_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def add_agent_to_user(self, user_id: int, agent_id: int) -> UserAgent:
        """
        Add an agent to a user's collection.
        
        Args:
            user_id: User ID
            agent_id: Agent ID
            
        Returns:
            Created UserAgent relationship
        """
        user_agent = UserAgent(user_id=user_id, agent_id=agent_id)
        self.db.add(user_agent)
        await self.db.flush()
        return user_agent
