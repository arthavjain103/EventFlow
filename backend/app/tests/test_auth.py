"""
Authentication Tests (Registration and Login)

Tests for POST /api/auth/register and POST /api/auth/login endpoints
following security best practices.
"""
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from httpx import AsyncClient

from app.core.config import settings


class TestUserRegistration:
    """Test suite for user registration endpoint."""

    @pytest.mark.asyncio
    async def test_register_valid_user_returns_201(self, async_client: AsyncClient):
        """
        Test successful user registration.
        
        Expected behavior:
        - Returns 201 Created status
        - Response includes user id, name, email, role, created_at
        - Response does NOT include password or password_hash
        - Default role is 'user'
        """
        response = await async_client.post(
            "/api/auth/register",
            json={
                "name": "John Doe",
                "email": "john@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        
        assert response.status_code == 201
        
        data = response.json()
        assert "id" in data
        assert data["name"] == "John Doe"
        assert data["email"] == "john@example.com"
        assert data["role"] == "user"
        assert "created_at" in data
        
        # Security: password must NOT be in response
        assert "password" not in data
        assert "password_hash" not in data

    @pytest.mark.asyncio
    async def test_register_duplicate_email_returns_409(self, async_client: AsyncClient):
        """
        Test registration with duplicate email.
        
        Expected behavior:
        - First registration succeeds (201)
        - Second registration with same email fails with 409 Conflict
        - Error response has consistent structure
        """
        # First registration - should succeed
        first_response = await async_client.post(
            "/api/auth/register",
            json={
                "name": "Jane Doe",
                "email": "jane@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        assert first_response.status_code == 201
        
        # Second registration with same email - should fail
        second_response = await async_client.post(
            "/api/auth/register",
            json={
                "name": "Jane Duplicate",
                "email": "jane@example.com",
                "password": "DifferentP@ssw0rd456"
            }
        )
        
        assert second_response.status_code == 409
        
        error_data = second_response.json()
        assert "error" in error_data
        assert error_data["error"]["code"] == "EMAIL_ALREADY_EXISTS"
        assert "email" in error_data["error"]["message"].lower()

    @pytest.mark.asyncio
    async def test_register_invalid_email_returns_422(self, async_client: AsyncClient):
        """
        Test registration with invalid email format.
        
        Expected behavior:
        - Returns 422 Unprocessable Entity
        - Error response includes validation details
        """
        invalid_emails = [
            "notanemail",
            "missing@domain",
            "@nodomain.com",
            "spaces in@email.com",
            "",
        ]
        
        for invalid_email in invalid_emails:
            response = await async_client.post(
                "/api/auth/register",
                json={
                    "name": "Test User",
                    "email": invalid_email,
                    "password": "SecureP@ssw0rd123"
                }
            )
            
            assert response.status_code == 422, f"Failed for email: {invalid_email}"
            
            error_data = response.json()
            assert "error" in error_data
            assert error_data["error"]["code"] == "VALIDATION_ERROR"

    @pytest.mark.asyncio
    async def test_register_weak_password_returns_422(self, async_client: AsyncClient):
        """
        Test registration with weak passwords.
        
        Password requirements:
        - Minimum 8 characters
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
        - At least one special character
        
        Expected behavior:
        - Returns 422 Unprocessable Entity
        - Error message explains password requirements
        """
        weak_passwords = [
            "short",                    # Too short
            "alllowercase123!",         # No uppercase
            "ALLUPPERCASE123!",         # No lowercase
            "NoDigitsHere!",            # No digits
            "NoSpecialChar123",         # No special characters
            "",                         # Empty
            "12345678",                 # Only digits
        ]
        
        for weak_password in weak_passwords:
            response = await async_client.post(
                "/api/auth/register",
                json={
                    "name": "Test User",
                    "email": "test@example.com",
                    "password": weak_password
                }
            )
            
            assert response.status_code == 422, f"Failed for password: {weak_password}"
            
            error_data = response.json()
            assert "error" in error_data
            assert error_data["error"]["code"] == "VALIDATION_ERROR"
            assert "password" in error_data["error"]["message"].lower()

    @pytest.mark.asyncio
    async def test_register_missing_required_fields_returns_422(self, async_client: AsyncClient):
        """
        Test registration with missing required fields.
        
        Expected behavior:
        - Returns 422 for missing name, email, or password
        - Error response indicates which field is missing
        """
        # Missing name
        response = await async_client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        assert response.status_code == 422
        
        # Missing email
        response = await async_client.post(
            "/api/auth/register",
            json={
                "name": "Test User",
                "password": "SecureP@ssw0rd123"
            }
        )
        assert response.status_code == 422
        
        # Missing password
        response = await async_client.post(
            "/api/auth/register",
            json={
                "name": "Test User",
                "email": "test@example.com"
            }
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_register_name_length_validation(self, async_client: AsyncClient):
        """
        Test registration with invalid name length.
        
        Expected behavior:
        - Name too short (< 2 chars) returns 422
        - Name too long (> 100 chars) returns 422
        """
        # Name too short
        response = await async_client.post(
            "/api/auth/register",
            json={
                "name": "A",
                "email": "test@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        assert response.status_code == 422
        
        # Name too long (101 characters)
        response = await async_client.post(
            "/api/auth/register",
            json={
                "name": "A" * 101,
                "email": "test@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_register_email_case_insensitive(self, async_client: AsyncClient):
        """
        Test that email matching is case-insensitive.
        
        Expected behavior:
        - john@example.com and JOHN@EXAMPLE.COM are treated as the same
        - Second registration should return 409 Conflict
        """
        # First registration
        response = await async_client.post(
            "/api/auth/register",
            json={
                "name": "John Doe",
                "email": "john@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        assert response.status_code == 201
        
        # Try to register with uppercase email
        response = await async_client.post(
            "/api/auth/register",
            json={
                "name": "John Uppercase",
                "email": "JOHN@EXAMPLE.COM",
                "password": "SecureP@ssw0rd123"
            }
        )
        assert response.status_code == 409


class TestUserLogin:
    """Test suite for user login endpoint."""

    @pytest.mark.asyncio
    async def test_login_valid_credentials_returns_jwt(self, async_client: AsyncClient):
        """
        Test successful login with valid credentials.
        
        Expected behavior:
        - Returns 200 OK
        - Response includes access_token and token_type
        - token_type is "bearer"
        - JWT can be decoded and contains sub (user_id), role, and exp
        """
        # First, register a user
        await async_client.post(
            "/api/auth/register",
            json={
                "name": "Test User",
                "email": "test@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        
        # Now login
        response = await async_client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"
        
        # Decode JWT to verify claims
        token = data["access_token"]
        decoded = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        
        assert "sub" in decoded  # subject (user_id)
        assert "role" in decoded
        assert decoded["role"] == "user"
        assert "exp" in decoded  # expiration time
        
        # Verify expiration is in the future
        exp_timestamp = decoded["exp"]
        assert exp_timestamp > datetime.now(UTC).timestamp()

    @pytest.mark.asyncio
    async def test_login_wrong_password_returns_401(self, async_client: AsyncClient):
        """
        Test login with wrong password.
        
        Expected behavior:
        - Returns 401 Unauthorized
        - Generic error message (no indication that email exists)
        """
        # Register a user
        await async_client.post(
            "/api/auth/register",
            json={
                "name": "Test User",
                "email": "test@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        
        # Try to login with wrong password
        response = await async_client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "WrongP@ssw0rd456"
            }
        )
        
        assert response.status_code == 401
        
        error_data = response.json()
        assert "error" in error_data
        assert error_data["error"]["code"] == "INVALID_CREDENTIALS"
        # Generic message - don't reveal if email exists
        assert "invalid" in error_data["error"]["message"].lower()

    @pytest.mark.asyncio
    async def test_login_unknown_email_returns_401(self, async_client: AsyncClient):
        """
        Test login with unknown email.
        
        Expected behavior:
        - Returns 401 Unauthorized
        - SAME error message as wrong password (prevent user enumeration)
        """
        # Try to login with non-existent email
        response = await async_client.post(
            "/api/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        
        assert response.status_code == 401
        
        error_data = response.json()
        assert "error" in error_data
        assert error_data["error"]["code"] == "INVALID_CREDENTIALS"
        # Same generic message - don't reveal if email doesn't exist
        assert "invalid" in error_data["error"]["message"].lower()

    @pytest.mark.asyncio
    async def test_login_case_insensitive_email(self, async_client: AsyncClient):
        """
        Test that login email matching is case-insensitive.
        
        Expected behavior:
        - Can login with different case variations of email
        """
        # Register with lowercase email
        await async_client.post(
            "/api/auth/register",
            json={
                "name": "Test User",
                "email": "test@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        
        # Login with uppercase email
        response = await async_client.post(
            "/api/auth/login",
            json={
                "email": "TEST@EXAMPLE.COM",
                "password": "SecureP@ssw0rd123"
            }
        )
        
        assert response.status_code == 200
        assert "access_token" in response.json()


class TestGetCurrentUser:
    """Test suite for get_current_user dependency."""

    @pytest.mark.asyncio
    async def test_valid_token_returns_user(self, async_client: AsyncClient):
        """
        Test accessing protected endpoint with valid JWT.
        
        Expected behavior:
        - Returns 200 OK
        - Returns current user data
        """
        # Register and login
        await async_client.post(
            "/api/auth/register",
            json={
                "name": "Test User",
                "email": "test@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        
        login_response = await async_client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "SecureP@ssw0rd123"
            }
        )
        
        token = login_response.json()["access_token"]
        
        # Access protected endpoint
        response = await async_client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["name"] == "Test User"
        assert data["role"] == "user"
        # Password should NOT be in response
        assert "password" not in data
        assert "password_hash" not in data

    @pytest.mark.asyncio
    async def test_missing_token_returns_401(self, async_client: AsyncClient):
        """
        Test accessing protected endpoint without token.
        
        Expected behavior:
        - Returns 401 Unauthorized
        - Error message indicates missing authentication
        """
        response = await async_client.get("/api/auth/me")
        
        assert response.status_code == 401
        
        error_data = response.json()
        assert "error" in error_data
        # Error code should indicate authentication required
        assert error_data["error"]["code"] in ["NOT_AUTHENTICATED", "MISSING_TOKEN"]

    @pytest.mark.asyncio
    async def test_invalid_token_returns_401(self, async_client: AsyncClient):
        """
        Test accessing protected endpoint with invalid JWT.
        
        Expected behavior:
        - Returns 401 Unauthorized
        - Error indicates invalid token
        """
        # Use a completely invalid token
        response = await async_client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer invalid_token_here"}
        )
        
        assert response.status_code == 401
        
        error_data = response.json()
        assert "error" in error_data
        assert error_data["error"]["code"] == "INVALID_TOKEN"

    @pytest.mark.asyncio
    async def test_expired_token_returns_401(self, async_client: AsyncClient):
        """
        Test accessing protected endpoint with expired JWT.
        
        Expected behavior:
        - Returns 401 Unauthorized
        - Error indicates token expired
        """
        # Create an expired token
        expired_payload = {
            "sub": "1",
            "role": "user",
            "exp": datetime.now(UTC) - timedelta(minutes=1)  # Expired 1 minute ago
        }
        expired_token = jwt.encode(
            expired_payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )
        
        response = await async_client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {expired_token}"}
        )
        
        assert response.status_code == 401
        
        error_data = response.json()
        assert "error" in error_data
        assert error_data["error"]["code"] in ["TOKEN_EXPIRED", "INVALID_TOKEN"]

    @pytest.mark.asyncio
    async def test_malformed_authorization_header_returns_401(self, async_client: AsyncClient):
        """
        Test malformed Authorization header.
        
        Expected behavior:
        - Returns 401 for missing "Bearer " prefix
        - Returns 401 for wrong scheme
        """
        # Missing Bearer prefix
        response = await async_client.get(
            "/api/auth/me",
            headers={"Authorization": "sometoken123"}
        )
        assert response.status_code == 401
        
        # Wrong scheme
        response = await async_client.get(
            "/api/auth/me",
            headers={"Authorization": "Basic sometoken123"}
        )
        assert response.status_code == 401
