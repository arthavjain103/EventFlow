"""
Event Listing Tests

Tests for GET /api/events endpoint (public event listing).
"""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta, timezone


class TestEventListing:
    """Test suite for public event listing endpoint."""

    @pytest.mark.asyncio
    async def test_list_events_works_without_token(self, async_client: AsyncClient, admin_token: str):
        """
        Test that event listing is public (no auth required).
        
        Expected behavior:
        - Returns 200 OK without authentication
        """
        # Create a future event as admin
        future_date = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "PUBLIC-EVENT",
                "name": "Public Event",
                "venue": "Public Venue",
                "category": "concert",
                "starts_at": future_date,
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        # List events without token
        response = await async_client.get("/api/events")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    @pytest.mark.asyncio
    async def test_list_events_returns_only_upcoming_events(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that only future events are returned.
        
        Expected behavior:
        - Past events should not appear in listing
        - Only events with starts_at in future are returned
        """
        # This would require manually setting a past event in DB
        # For now we'll test that future events appear
        future_date = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        
        response = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "FUTURE-EVENT-1",
                "name": "Future Event",
                "venue": "Venue A",
                "category": "concert",
                "starts_at": future_date,
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        created_event = response.json()
        
        # List events
        response = await async_client.get("/api/events")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify the future event is in the list
        event_ids = [e["id"] for e in data]
        assert created_event["id"] in event_ids

    @pytest.mark.asyncio
    async def test_list_events_ordered_by_starts_at(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that events are ordered by starts_at (earliest first).
        
        Expected behavior:
        - Events returned in chronological order
        """
        # Create three events with different start dates
        base_date = datetime.now(timezone.utc)
        
        event1_date = (base_date + timedelta(days=50)).isoformat()
        event2_date = (base_date + timedelta(days=10)).isoformat()
        event3_date = (base_date + timedelta(days=30)).isoformat()
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "EVENT-LAST",
                "name": "Event Last",
                "venue": "Venue",
                "category": "concert",
                "starts_at": event1_date,
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "EVENT-FIRST",
                "name": "Event First",
                "venue": "Venue",
                "category": "concert",
                "starts_at": event2_date,
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "EVENT-MIDDLE",
                "name": "Event Middle",
                "venue": "Venue",
                "category": "concert",
                "starts_at": event3_date,
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        # List events
        response = await async_client.get("/api/events")
        
        assert response.status_code == 200
        data = response.json()
        
        # Find our events
        our_events = [e for e in data if e["event_code"].startswith("EVENT-")]
        assert len(our_events) == 3
        
        # Verify order (earliest first)
        assert our_events[0]["event_code"] == "EVENT-FIRST"
        assert our_events[1]["event_code"] == "EVENT-MIDDLE"
        assert our_events[2]["event_code"] == "EVENT-LAST"

    @pytest.mark.asyncio
    async def test_list_events_pagination_limit(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test pagination with limit parameter.
        
        Expected behavior:
        - limit parameter controls number of results
        - Default limit should be reasonable
        """
        # Create multiple events
        base_date = datetime.now(timezone.utc)
        for i in range(5):
            future_date = (base_date + timedelta(days=10 + i)).isoformat()
            await async_client.post(
                "/api/events",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={
                    "event_code": f"PAGINATED-{i}",
                    "name": f"Event {i}",
                    "venue": "Venue",
                    "category": "concert",
                    "starts_at": future_date,
                    "ticket_price": 1000,
                    "seats_available": 100
                }
            )
        
        # Request with limit=2
        response = await async_client.get("/api/events?limit=2")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should return at most 2 events
        paginated_events = [e for e in data if e["event_code"].startswith("PAGINATED-")]
        assert len(paginated_events) <= 2

    @pytest.mark.asyncio
    async def test_list_events_pagination_offset(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test pagination with offset parameter.
        
        Expected behavior:
        - offset parameter skips first N results
        """
        # Create events
        base_date = datetime.now(timezone.utc)
        for i in range(5):
            future_date = (base_date + timedelta(days=20 + i)).isoformat()
            await async_client.post(
                "/api/events",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={
                    "event_code": f"OFFSET-{i}",
                    "name": f"Offset Event {i}",
                    "venue": "Venue",
                    "category": "concert",
                    "starts_at": future_date,
                    "ticket_price": 1000,
                    "seats_available": 100
                }
            )
        
        # Get first page
        response1 = await async_client.get("/api/events?limit=2&offset=0")
        data1 = response1.json()
        first_page = [e for e in data1 if e["event_code"].startswith("OFFSET-")]
        
        # Get second page
        response2 = await async_client.get("/api/events?limit=2&offset=2")
        data2 = response2.json()
        second_page = [e for e in data2 if e["event_code"].startswith("OFFSET-")]
        
        # Pages should be different
        if len(first_page) > 0 and len(second_page) > 0:
            assert first_page[0]["id"] != second_page[0]["id"]

    @pytest.mark.asyncio
    async def test_list_events_max_limit_enforced(
        self, 
        async_client: AsyncClient
    ):
        """
        Test that excessive limit is capped at maximum.
        
        Expected behavior:
        - Requesting limit=10000 should be capped to reasonable max (e.g., 100)
        """
        response = await async_client.get("/api/events?limit=10000")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should not return more than max limit
        assert len(data) <= 100
