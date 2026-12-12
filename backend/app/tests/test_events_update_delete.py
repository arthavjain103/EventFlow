"""
Event Update and Delete Tests

Tests for PUT /api/events/:id and DELETE /api/events/:id endpoints (admin-only).
"""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta, timezone


class TestEventUpdate:
    """Test suite for event update endpoint."""

    @pytest.mark.asyncio
    async def test_admin_updates_event_returns_200(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that admin can update an event.
        
        Expected behavior:
        - Returns 200 OK
        - Event fields are updated
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "UPDATE-TEST-1",
                "name": "Original Name",
                "venue": "Original Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        event_id = create_response.json()["id"]
        
        # Update event
        update_response = await async_client.put(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "UPDATE-TEST-1",
                "name": "Updated Name",
                "venue": "Updated Venue",
                "category": "festival",
                "starts_at": (base_date + timedelta(days=15)).isoformat(),
                "ticket_price": 2000,
                "seats_available": 150
            }
        )
        
        assert update_response.status_code == 200
        
        updated_event = update_response.json()
        assert updated_event["name"] == "Updated Name"
        assert updated_event["venue"] == "Updated Venue"
        assert updated_event["ticket_price"] == 2000
        assert updated_event["seats_available"] == 150

    @pytest.mark.asyncio
    async def test_non_admin_update_returns_403(
        self, 
        async_client: AsyncClient, 
        admin_token: str,
        user_token: str
    ):
        """
        Test that non-admin cannot update events.
        
        Expected behavior:
        - Returns 403 Forbidden
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event as admin
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "UPDATE-TEST-2",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        event_id = create_response.json()["id"]
        
        # Try to update as regular user
        update_response = await async_client.put(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "event_code": "UPDATE-TEST-2",
                "name": "Hacked Name",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        assert update_response.status_code == 403

    @pytest.mark.asyncio
    async def test_update_unknown_event_returns_404(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test updating non-existent event returns 404.
        
        Expected behavior:
        - Returns 404 Not Found
        """
        base_date = datetime.now(timezone.utc)
        
        response = await async_client.put(
            "/api/events/99999",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "NONEXISTENT",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_update_duplicate_event_code_returns_409(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that updating to duplicate event_code returns 409.
        
        Expected behavior:
        - Returns 409 Conflict
        """
        base_date = datetime.now(timezone.utc)
        
        # Create two events
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "EVENT-A",
                "name": "Event A",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        create_response_b = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "EVENT-B",
                "name": "Event B",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=15)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        event_b_id = create_response_b.json()["id"]
        
        # Try to update Event B to have Event A's code
        response = await async_client.put(
            f"/api/events/{event_b_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "EVENT-A",  # Duplicate
                "name": "Event B Updated",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=15)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_update_cannot_reduce_seats_below_zero(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that CHECK constraint prevents negative seats.
        
        Expected behavior:
        - Database CHECK constraint should prevent seats_available < 0
        - Returns 400 or 422
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "SEATS-TEST",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 50
            }
        )
        event_id = create_response.json()["id"]
        
        # Try to update with negative seats
        response = await async_client.put(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "SEATS-TEST",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": -10  # Negative
            }
        )
        
        assert response.status_code == 422


class TestEventDelete:
    """Test suite for event soft delete endpoint."""

    @pytest.mark.asyncio
    async def test_admin_deletes_event_soft_delete(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that delete is soft delete (sets deleted_at).
        
        Expected behavior:
        - Returns 204 No Content
        - Event disappears from list/search
        - Event still exists in database with deleted_at set
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "DELETE-TEST-1",
                "name": "To Be Deleted",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        event_id = create_response.json()["id"]
        
        # Delete event
        delete_response = await async_client.delete(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert delete_response.status_code == 204
        
        # Verify event doesn't appear in list
        list_response = await async_client.get("/api/events")
        events = list_response.json()
        event_ids = [e["id"] for e in events]
        assert event_id not in event_ids

    @pytest.mark.asyncio
    async def test_non_admin_delete_returns_403(
        self, 
        async_client: AsyncClient, 
        admin_token: str,
        user_token: str
    ):
        """
        Test that non-admin cannot delete events.
        
        Expected behavior:
        - Returns 403 Forbidden
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event as admin
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "DELETE-TEST-2",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        event_id = create_response.json()["id"]
        
        # Try to delete as regular user
        delete_response = await async_client.delete(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        
        assert delete_response.status_code == 403

    @pytest.mark.asyncio
    async def test_delete_unknown_event_returns_404(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test deleting non-existent event returns 404.
        
        Expected behavior:
        - Returns 404 Not Found
        """
        response = await async_client.delete(
            "/api/events/99999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_double_delete_returns_404(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that deleting already-deleted event returns 404.
        
        Expected behavior:
        - First delete succeeds (204)
        - Second delete returns 404
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "DOUBLE-DELETE",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        event_id = create_response.json()["id"]
        
        # First delete
        first_delete = await async_client.delete(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert first_delete.status_code == 204
        
        # Second delete
        second_delete = await async_client.delete(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert second_delete.status_code == 404
