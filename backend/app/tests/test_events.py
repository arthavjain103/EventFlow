"""
Event Management Tests

Tests for POST /api/events endpoint (admin-only event creation).
"""
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient


class TestEventCreation:
    """Test suite for admin event creation endpoint."""

    @pytest.mark.asyncio
    async def test_admin_creates_event_returns_201(self, async_client: AsyncClient, admin_token: str):
        """
        Test successful event creation by admin.
        
        Expected behavior:
        - Admin can create events
        - Returns 201 Created
        - Response includes all event fields
        - starts_at must be in the future
        """
        future_date = (datetime.now(UTC) + timedelta(days=30)).isoformat()
        
        response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "CONCERT-2024-NYC",
                "name": "Summer Music Festival",
                "venue": "Madison Square Garden",
                "category": "concert",
                "starts_at": future_date,
                "ticket_price": 5000,  # ₹50.00 in paise
                "seats_available": 1000
            }
        )
        
        assert response.status_code == 201
        
        data = response.json()
        assert data["event_code"] == "CONCERT-2024-NYC"
        assert data["name"] == "Summer Music Festival"
        assert data["venue"] == "Madison Square Garden"
        assert data["category"] == "concert"
        assert data["ticket_price"] == 5000
        assert data["seats_available"] == 1000
        assert "id" in data
        assert "created_at" in data

    @pytest.mark.asyncio
    async def test_normal_user_creates_event_returns_403(
        self, 
        async_client: AsyncClient, 
        user_token: str
    ):
        """
        Test that normal users cannot create events.
        
        Expected behavior:
        - Returns 403 Forbidden
        - Error indicates insufficient permissions
        """
        future_date = (datetime.now(UTC) + timedelta(days=30)).isoformat()
        
        response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "event_code": "CONCERT-2024-NYC",
                "name": "Summer Music Festival",
                "venue": "Madison Square Garden",
                "category": "concert",
                "starts_at": future_date,
                "ticket_price": 5000,
                "seats_available": 1000
            }
        )
        
        assert response.status_code == 403
        
        error_data = response.json()
        assert "error" in error_data
        assert error_data["error"]["code"] == "FORBIDDEN"

    @pytest.mark.asyncio
    async def test_no_token_returns_401(self, async_client: AsyncClient):
        """
        Test that unauthenticated requests are rejected.
        
        Expected behavior:
        - Returns 401 Unauthorized
        """
        future_date = (datetime.now(UTC) + timedelta(days=30)).isoformat()
        
        response = await async_client.post(
            "/api/events",
            json={
                "event_code": "CONCERT-2024-NYC",
                "name": "Summer Music Festival",
                "venue": "Madison Square Garden",
                "category": "concert",
                "starts_at": future_date,
                "ticket_price": 5000,
                "seats_available": 1000
            }
        )
        
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_duplicate_event_code_returns_409(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that duplicate event codes are rejected.
        
        Expected behavior:
        - First creation succeeds (201)
        - Second creation with same event_code fails (409)
        - Error message indicates duplicate event_code
        """
        future_date = (datetime.now(UTC) + timedelta(days=30)).isoformat()
        
        event_data = {
            "event_code": "UNIQUE-EVENT-CODE",
            "name": "First Event",
            "venue": "Venue A",
            "category": "conference",
            "starts_at": future_date,
            "ticket_price": 1000,
            "seats_available": 100
        }
        
        # First creation should succeed
        first_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json=event_data
        )
        assert first_response.status_code == 201
        
        # Second creation with same event_code should fail
        event_data["name"] = "Second Event"
        second_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json=event_data
        )
        
        assert second_response.status_code == 409
        
        error_data = second_response.json()
        assert "error" in error_data
        assert error_data["error"]["code"] == "EVENT_CODE_EXISTS"
        assert "event_code" in error_data["error"]["message"].lower()

    @pytest.mark.asyncio
    async def test_negative_ticket_price_returns_422(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that negative ticket prices are rejected.
        
        Expected behavior:
        - Returns 422 Unprocessable Entity
        - Error indicates price must be non-negative
        """
        future_date = (datetime.now(UTC) + timedelta(days=30)).isoformat()
        
        response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "NEGATIVE-PRICE",
                "name": "Bad Event",
                "venue": "Venue A",
                "category": "concert",
                "starts_at": future_date,
                "ticket_price": -1000,  # Negative price
                "seats_available": 100
            }
        )
        
        assert response.status_code == 422
        
        error_data = response.json()
        assert "error" in error_data
        assert error_data["error"]["code"] == "VALIDATION_ERROR"

    @pytest.mark.asyncio
    async def test_negative_seats_returns_422(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that negative seat counts are rejected.
        
        Expected behavior:
        - Returns 422 Unprocessable Entity
        - Error indicates seats_available must be non-negative
        """
        future_date = (datetime.now(UTC) + timedelta(days=30)).isoformat()
        
        response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "NEGATIVE-SEATS",
                "name": "Bad Event",
                "venue": "Venue A",
                "category": "concert",
                "starts_at": future_date,
                "ticket_price": 1000,
                "seats_available": -50  # Negative seats
            }
        )
        
        assert response.status_code == 422
        
        error_data = response.json()
        assert "error" in error_data
        assert error_data["error"]["code"] == "VALIDATION_ERROR"

    @pytest.mark.asyncio
    async def test_starts_at_in_past_returns_422(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that events with start dates in the past are rejected.
        
        Expected behavior:
        - Returns 422 Unprocessable Entity
        - Error indicates starts_at must be in the future
        """
        past_date = (datetime.now(UTC) - timedelta(days=1)).isoformat()
        
        response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "PAST-EVENT",
                "name": "Past Event",
                "venue": "Venue A",
                "category": "concert",
                "starts_at": past_date,  # Past date
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        assert response.status_code == 422
        
        error_data = response.json()
        assert "error" in error_data
        assert error_data["error"]["code"] == "VALIDATION_ERROR"
        assert "future" in error_data["error"]["message"].lower()

    @pytest.mark.asyncio
    async def test_zero_ticket_price_allowed(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that free events (price = 0) are allowed.
        
        Expected behavior:
        - Returns 201 Created
        - ticket_price can be 0 (free events)
        """
        future_date = (datetime.now(UTC) + timedelta(days=30)).isoformat()
        
        response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "FREE-EVENT",
                "name": "Free Community Event",
                "venue": "Park",
                "category": "community",
                "starts_at": future_date,
                "ticket_price": 0,  # Free event
                "seats_available": 500
            }
        )
        
        assert response.status_code == 201
        
        data = response.json()
        assert data["ticket_price"] == 0

    @pytest.mark.asyncio
    async def test_zero_seats_allowed(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that events with 0 seats are allowed (sold out events).
        
        Expected behavior:
        - Returns 201 Created
        - seats_available can be 0
        """
        future_date = (datetime.now(UTC) + timedelta(days=30)).isoformat()
        
        response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "SOLDOUT-EVENT",
                "name": "Sold Out Event",
                "venue": "Small Venue",
                "category": "concert",
                "starts_at": future_date,
                "ticket_price": 10000,
                "seats_available": 0  # Sold out
            }
        )
        
        assert response.status_code == 201
        
        data = response.json()
        assert data["seats_available"] == 0
