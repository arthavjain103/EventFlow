"""
Authentication Service

Business logic for user authentication and registration.
"""
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password, create_access_token
from app.repositories.user_repository import UserRepository
from app.models.user import User

# Dummy hash for timing attack prevention
# Pre-generated valid Argon2 hash to ensure constant-time behavior
_DUMMY_PASSWORD_HASH = "$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQxMjM0NTY3OA$qLml0VW2DXcYwsXdRZKZnZJZBzqMqEbH0QZZzN5OZxo"


class AuthService:
    """Service for authentication operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
    
    async def register(self, name: str, email: str, password: str) -> User:
        """
        Register a new user.
        
        Args:
            name: User's display name
            email: User's email
            password: Plain text password (will be hashed)
            
        Returns:
            Created User instance
            
        Raises:
            HTTPException: 409 if email already exists
        """
        # Check if email already exists (case-insensitive)
        existing_user = await self.user_repo.get_by_email(email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": {
                        "code": "EMAIL_ALREADY_EXISTS",
                        "message": "A user with this email already exists"
                    }
                }
            )
        
        # Hash password
        password_hash = hash_password(password)
        
        # Create user
        user = await self.user_repo.create(
            name=name,
            email=email,
            password_hash=password_hash,
            role="user"
        )
        
        return user
    
    async def login(self, email: str, password: str) -> str:
        """
        Authenticate user and generate JWT token.
        
        Uses constant-time comparison to prevent timing attacks:
        - Always performs password verification (even when user doesn't exist)
        - Returns same error message for invalid email or password
        
        Args:
            email: User's email
            password: Plain text password
            
        Returns:
            JWT access token
            
        Raises:
            HTTPException: 401 if credentials are invalid
        """
        # Get user by email (case-insensitive)
        user = await self.user_repo.get_by_email(email)
        
        # Always verify password to prevent timing attacks
        password_hash = user.password_hash if user else _DUMMY_PASSWORD_HASH
        is_valid = verify_password(password, password_hash)
        
        # Check both user exists and password is valid
        if user is None or not is_valid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error": {
                        "code": "INVALID_CREDENTIALS",
                        "message": "Invalid email or password"
                    }
                }
            )
        
        # Generate JWT token
        access_token = create_access_token(user_id=user.id, role=user.role)
        return access_token
    
    async def get_user_by_id(self, user_id: int) -> User:
        """
        Get user by ID.
        
        Args:
            user_id: User ID
            
        Returns:
            User instance
            
        Raises:
            HTTPException: 404 if user not found
        """
        user = await self.user_repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "USER_NOT_FOUND",
                        "message": "User not found"
                    }
                }
            )
        return user
