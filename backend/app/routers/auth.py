"""
Authentication Router

API endpoints for user authentication.
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.auth import RegisterRequest, UserResponse, LoginRequest, TokenResponse
from app.services.auth_service import AuthService
from app.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db)
) -> UserResponse:
    """
    Register a new user.
    
    - **name**: User's display name (2-100 characters)
    - **email**: Valid email address (will be stored as lowercase)
    - **password**: Strong password (min 8 chars, with uppercase, lowercase, digit, special char)
    
    Returns:
        Created user data (without password)
        
    Raises:
        409: Email already exists
        422: Validation error (invalid email, weak password, etc.)
    """
    auth_service = AuthService(db)
    user = await auth_service.register(
        name=request.name,
        email=request.email,
        password=request.password
    )
    
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    """
    Login and get JWT access token.
    
    - **email**: User's email address
    - **password**: User's password
    
    Returns:
        JWT access token
        
    Raises:
        401: Invalid credentials (wrong email or password)
    """
    auth_service = AuthService(db)
    access_token = await auth_service.login(
        email=request.email,
        password=request.password
    )
    
    return TokenResponse(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user)
) -> UserResponse:
    """
    Get current authenticated user.
    
    Requires:
        Authorization: Bearer <token>
        
    Returns:
        Current user data (without password)
        
    Raises:
        401: Missing, invalid, or expired token
    """
    return UserResponse.model_validate(current_user)
