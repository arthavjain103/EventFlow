"""
Tests for GET /api/events/:id endpoint
"""
import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient


@pytest.mark.asyncio
class TestGetEventById:
    """Test GET /api/events/:id endpoint"""

    async def test_get_existing_event_returns_200(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Public endpoint should return event details"""
        # Create event
        base_date = datetime.now(timezone.utc)
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "GET-TEST-01",
                "name": "Test Event",
                "venue": "Test Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=5)).isoformat(),
                "ticket_price": 2000,
                "seats_available": 100,
            },
        )
        assert create_response.status_code == 201
        event_id = create_response.json()["id"]

        # Get event (no auth required)
        response = await async_client.get(f"/api/events/{event_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == event_id
        assert data["event_code"] == "GET-TEST-01"
        assert data["name"] == "Test Event"
        assert data["venue"] == "Test Venue"
        assert data["category"] == "concert"
        assert data["ticket_price"] == 2000
        assert data["seats_available"] == 100

    async def test_get_nonexistent_event_returns_404(
        self, async_client: AsyncClient
    ):
        """Should return 404 for non-existent event"""
        response = await async_client.get("/api/events/99999")

        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "EVENT_NOT_FOUND"

    async def test_get_deleted_event_returns_404(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Soft-deleted events should not be accessible"""
        # Create event
        base_date = datetime.now(timezone.utc)
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "GET-DELETE-01",
                "name": "To Delete",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=5)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 50,
            },
        )
        event_id = create_response.json()["id"]

        # Soft delete
        delete_response = await async_client.delete(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert delete_response.status_code == 204

        # Try to get deleted event
        response = await async_client.get(f"/api/events/{event_id}")

        assert response.status_code == 404
        data = response.json()
        assert data["error"]["code"] == "EVENT_NOT_FOUND"
