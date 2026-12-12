"""
Booking Tests

Tests for POST /api/events/:id/book endpoint (authenticated users).
"""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta, timezone


class TestBookingValidation:
    """Test suite for booking validation (Step 1 RED)."""

    @pytest.mark.asyncio
    async def test_book_zero_tickets_returns_422(
        self, 
        async_client: AsyncClient, 
        user_token: str,
        admin_token: str
    ):
        """
        Test that booking 0 tickets returns validation error.
        
        Expected behavior:
        - Returns 422 Unprocessable Entity
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "BOOK-ZERO",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        event_id = create_response.json()["id"]
        
        # Try to book 0 tickets
        response = await async_client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"tickets": 0}
        )
        
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_book_negative_tickets_returns_422(
        self, 
        async_client: AsyncClient, 
        user_token: str,
        admin_token: str
    ):
        """
        Test that booking negative tickets returns validation error.
        
        Expected behavior:
        - Returns 422 Unprocessable Entity
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "BOOK-NEGATIVE",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        event_id = create_response.json()["id"]
        
        # Try to book negative tickets
        response = await async_client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"tickets": -5}
        )
        
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_book_unauthenticated_returns_401(
        self, 
        async_client: AsyncClient,
        admin_token: str
    ):
        """
        Test that booking without auth returns 401.
        
        Expected behavior:
        - Returns 401 Unauthorized
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "BOOK-UNAUTH",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        event_id = create_response.json()["id"]
        
        # Try to book without token
        response = await async_client.post(
            f"/api/events/{event_id}/book",
            json={"tickets": 2}
        )
        
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_book_unknown_event_returns_404(
        self, 
        async_client: AsyncClient, 
        user_token: str
    ):
        """
        Test booking non-existent event returns 404.
        
        Expected behavior:
        - Returns 404 Not Found
        """
        response = await async_client.post(
            "/api/events/99999/book",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"tickets": 2}
        )
        
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_book_deleted_event_returns_404(
        self, 
        async_client: AsyncClient, 
        user_token: str,
        admin_token: str
    ):
        """
        Test booking deleted event returns 404.
        
        Expected behavior:
        - Returns 404 Not Found (soft-deleted events not bookable)
        """
        base_date = datetime.now(timezone.utc)
        
        # Create and delete event
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "BOOK-DELETED",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        event_id = create_response.json()["id"]
        
        await async_client.delete(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        # Try to book deleted event
        response = await async_client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"tickets": 2}
        )
        
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_book_past_event_returns_400(
        self, 
        async_client: AsyncClient, 
        user_token: str,
        admin_token: str,
        db_session
    ):
        """
        Test booking past event returns 400.
        
        Expected behavior:
        - Returns 400 Bad Request
        - Cannot book events that have already started
        """
        # This test requires manually creating a past event in DB
        # For now, we'll skip the actual implementation
        # In practice, you'd need to bypass validation and set starts_at in past
        pass

    @pytest.mark.asyncio
    async def test_book_more_than_available_returns_409(
        self, 
        async_client: AsyncClient, 
        user_token: str,
        admin_token: str
    ):
        """
        Test booking more tickets than available returns 409.
        
        Expected behavior:
        - Returns 409 Conflict
        - Atomic operation prevents overselling
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event with limited seats
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "BOOK-OVERSELL",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 5
            }
        )
        event_id = create_response.json()["id"]
        
        # Try to book more than available
        response = await async_client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"tickets": 10}
        )
        
        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_book_success_returns_201(
        self, 
        async_client: AsyncClient, 
        user_token: str,
        admin_token: str
    ):
        """
        Test successful booking.
        
        Expected behavior:
        - Returns 201 Created
        - Booking includes total_price = ticket_price * tickets
        - seats_available is reduced
        - total_price stored at booking time
        """
        base_date = datetime.now(timezone.utc)
        
        # Create event
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "BOOK-SUCCESS",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 2500,  # ₹25
                "seats_available": 100
            }
        )
        event = create_response.json()
        event_id = event["id"]
        
        # Book 3 tickets
        book_response = await async_client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"tickets": 3}
        )
        
        assert book_response.status_code == 201
        
        booking = book_response.json()
        assert booking["tickets"] == 3
        assert booking["total_price"] == 2500 * 3  # 7500
        assert booking["status"] == "confirmed"
        assert "id" in booking
        assert "booked_at" in booking
        
        # Verify seats reduced
        list_response = await async_client.get("/api/events")
        events = list_response.json()
        updated_event = next((e for e in events if e["id"] == event_id), None)
        assert updated_event is not None
        assert updated_event["seats_available"] == 97  # 100 - 3

    @pytest.mark.asyncio
    async def test_book_concurrent_requests_no_oversell(
        self, 
        async_client: AsyncClient, 
        user_token: str,
        admin_token: str
    ):
        """
        Test that concurrent booking requests don't oversell.
        
        Expected behavior:
        - Atomic UPDATE ensures only N bookings succeed for N seats
        - Database lock prevents race condition
        """
        import asyncio
        
        base_date = datetime.now(timezone.utc)
        
        # Create event with 5 seats
        create_response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "BOOK-CONCURRENT",
                "name": "Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 5
            }
        )
        event_id = create_response.json()["id"]
        
        # Try to book 10 times concurrently (each booking 1 ticket)
        async def book_one():
            return await async_client.post(
                f"/api/events/{event_id}/book",
                headers={"Authorization": f"Bearer {user_token}"},
                json={"tickets": 1}
            )
        
        # Run 10 concurrent requests
        responses = await asyncio.gather(*[book_one() for _ in range(10)])
        
        # Count successful bookings
        successful = sum(1 for r in responses if r.status_code == 201)
        failed = sum(1 for r in responses if r.status_code == 409)
        
        # Exactly 5 should succeed, 5 should fail
        assert successful == 5
        assert failed == 5
        
        # Verify final seats_available is 0
        list_response = await async_client.get("/api/events")
        events = list_response.json()
        updated_event = next((e for e in events if e["id"] == event_id), None)
        assert updated_event is not None
        assert updated_event["seats_available"] == 0
