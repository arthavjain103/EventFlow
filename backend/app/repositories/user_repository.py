"""
User Repository

Data access layer for user operations.
"""
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    """Repository for user database operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, name: str, email: str, password_hash: str, role: str = "user") -> User:
        """
        Create a new user.
        
        Args:
            name: User's display name
            email: User's email (will be stored as lowercase)
            password_hash: Argon2 hashed password
            role: User role (default: 'user')
            
        Returns:
            Created User instance
        """
        user = User(
            name=name,
            email=email.lower(),  # Store email as lowercase for case-insensitive matching
            password_hash=password_hash,
            role=role,
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email (case-insensitive).
        
        Args:
            email: Email to search for
            
        Returns:
            User if found, None otherwise
        """
        result = await self.db.execute(
            select(User).where(func.lower(User.email) == email.lower())
        )
        return result.scalar_one_or_none()
    
    async def get_by_id(self, user_id: int) -> Optional[User]:
        """
        Get user by ID.
        
        Args:
            user_id: User ID
            
        Returns:
            User if found, None otherwise
        """
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()
