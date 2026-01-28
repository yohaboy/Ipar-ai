"""
Base repository with common CRUD operations.
Provides a clean abstraction over database operations.
"""
from typing import Generic, TypeVar, Type, Optional, List, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func
from sqlalchemy.orm import selectinload

from app.db.base_class import Base
from app.core.exceptions import NotFoundException

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """
    Base repository with common CRUD operations.
    All repositories should inherit from this class.
    """
    
    def __init__(self, model: Type[ModelType], db: AsyncSession):
        self.model = model
        self.db = db
    
    async def get_by_id(
        self,
        id: int,
        *,
        load_relationships: Optional[List[str]] = None
    ) -> Optional[ModelType]:
        """
        Get a single record by ID.
        
        Args:
            id: Record ID
            load_relationships: List of relationship names to eager load
            
        Returns:
            Model instance or None
        """
        query = select(self.model).where(self.model.id == id)
        
        if load_relationships:
            for rel in load_relationships:
                query = query.options(selectinload(getattr(self.model, rel)))
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_by_id_or_404(
        self,
        id: int,
        *,
        load_relationships: Optional[List[str]] = None
    ) -> ModelType:
        """
        Get a single record by ID or raise 404.
        
        Args:
            id: Record ID
            load_relationships: List of relationship names to eager load
            
        Returns:
            Model instance
            
        Raises:
            NotFoundException: If record not found
        """
        instance = await self.get_by_id(id, load_relationships=load_relationships)
        if not instance:
            raise NotFoundException(self.model.__name__, id)
        return instance
    
    async def get_all(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
        load_relationships: Optional[List[str]] = None
    ) -> List[ModelType]:
        """
        Get all records with pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            load_relationships: List of relationship names to eager load
            
        Returns:
            List of model instances
        """
        query = select(self.model).offset(skip).limit(limit)
        
        if load_relationships:
            for rel in load_relationships:
                query = query.options(selectinload(getattr(self.model, rel)))
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def create(self, **kwargs) -> ModelType:
        """
        Create a new record.
        
        Args:
            **kwargs: Model fields
            
        Returns:
            Created model instance
        """
        instance = self.model(**kwargs)
        self.db.add(instance)
        await self.db.flush()
        await self.db.refresh(instance)
        return instance
    
    async def update(
        self,
        id: int,
        **kwargs
    ) -> Optional[ModelType]:
        """
        Update a record by ID.
        
        Args:
            id: Record ID
            **kwargs: Fields to update
            
        Returns:
            Updated model instance or None
        """
        stmt = (
            update(self.model)
            .where(self.model.id == id)
            .values(**kwargs)
            .returning(self.model)
        )
        result = await self.db.execute(stmt)
        await self.db.flush()
        return result.scalar_one_or_none()
    
    async def delete(self, id: int) -> bool:
        """
        Delete a record by ID.
        
        Args:
            id: Record ID
            
        Returns:
            True if deleted, False if not found
        """
        stmt = delete(self.model).where(self.model.id == id)
        result = await self.db.execute(stmt)
        await self.db.flush()
        return result.rowcount > 0
    
    async def count(self, **filters) -> int:
        """
        Count records matching filters.
        
        Args:
            **filters: Filter conditions
            
        Returns:
            Count of matching records
        """
        query = select(func.count(self.model.id))
        
        for key, value in filters.items():
            query = query.where(getattr(self.model, key) == value)
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    async def exists(self, **filters) -> bool:
        """
        Check if a record exists matching filters.
        
        Args:
            **filters: Filter conditions
            
        Returns:
            True if exists, False otherwise
        """
        count = await self.count(**filters)
        return count > 0
    
    async def get_by(
        self,
        *,
        load_relationships: Optional[List[str]] = None,
        **filters
    ) -> Optional[ModelType]:
        """
        Get a single record by filters.
        
        Args:
            load_relationships: List of relationship names to eager load
            **filters: Filter conditions
            
        Returns:
            Model instance or None
        """
        query = select(self.model)
        
        for key, value in filters.items():
            query = query.where(getattr(self.model, key) == value)
        
        if load_relationships:
            for rel in load_relationships:
                query = query.options(selectinload(getattr(self.model, rel)))
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_many_by(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
        load_relationships: Optional[List[str]] = None,
        order_by: Optional[Any] = None,
        **filters
    ) -> List[ModelType]:
        """
        Get multiple records by filters.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            load_relationships: List of relationship names to eager load
            order_by: Order by clause
            **filters: Filter conditions
            
        Returns:
            List of model instances
        """
        query = select(self.model)
        
        for key, value in filters.items():
            query = query.where(getattr(self.model, key) == value)
        
        if order_by is not None:
            query = query.order_by(order_by)
        
        query = query.offset(skip).limit(limit)
        
        if load_relationships:
            for rel in load_relationships:
                query = query.options(selectinload(getattr(self.model, rel)))
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
