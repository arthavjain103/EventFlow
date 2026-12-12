"""
Event Search Tests

Tests for GET /api/events/search endpoint (public event search with filters).
"""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta, timezone


class TestEventSearch:
    """Test suite for public event search endpoint."""

    @pytest.mark.asyncio
    async def test_search_by_name(self, async_client: AsyncClient, admin_token: str):
        """
        Test search by event name (case-insensitive partial match).
        
        Expected behavior:
        - q parameter searches in event name
        - Case-insensitive
        - Partial match
        """
        base_date = datetime.now(timezone.utc)
        
        # Create events with different names
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "SEARCH-CONCERT-1",
                "name": "Rock Concert 2024",
                "venue": "Stadium A",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 5000,
                "seats_available": 100
            }
        )
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "SEARCH-SPORTS-1",
                "name": "Football Match",
                "venue": "Stadium B",
                "category": "sports",
                "starts_at": (base_date + timedelta(days=15)).isoformat(),
                "ticket_price": 3000,
                "seats_available": 200
            }
        )
        
        # Search for "concert" (case-insensitive)
        response = await async_client.get("/api/events/search?q=concert")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should find the concert event
        names = [e["name"] for e in data]
        assert any("Concert" in name for name in names)

    @pytest.mark.asyncio
    async def test_search_by_venue(self, async_client: AsyncClient, admin_token: str):
        """
        Test search by venue (case-insensitive partial match).
        
        Expected behavior:
        - venue parameter filters by venue
        - Case-insensitive
        - Partial match
        """
        base_date = datetime.now(timezone.utc)
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "VENUE-MSG-1",
                "name": "Event at MSG",
                "venue": "Madison Square Garden",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 5000,
                "seats_available": 100
            }
        )
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "VENUE-PARK-1",
                "name": "Event at Park",
                "venue": "Central Park",
                "category": "outdoor",
                "starts_at": (base_date + timedelta(days=15)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 500
            }
        )
        
        # Search for "madison" in venue
        response = await async_client.get("/api/events/search?venue=madison")
        
        assert response.status_code == 200
        data = response.json()
        
        venues = [e["venue"] for e in data]
        assert any("Madison" in venue for venue in venues)

    @pytest.mark.asyncio
    async def test_search_by_category(self, async_client: AsyncClient, admin_token: str):
        """
        Test search by category (exact match).
        
        Expected behavior:
        - category parameter filters by exact category
        """
        base_date = datetime.now(timezone.utc)
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "CAT-CONCERT-1",
                "name": "Music Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 5000,
                "seats_available": 100
            }
        )
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "CAT-SPORTS-1",
                "name": "Sports Event",
                "venue": "Venue",
                "category": "sports",
                "starts_at": (base_date + timedelta(days=15)).isoformat(),
                "ticket_price": 3000,
                "seats_available": 200
            }
        )
        
        # Search for category=concert
        response = await async_client.get("/api/events/search?category=concert")
        
        assert response.status_code == 200
        data = response.json()
        
        categories = [e["category"] for e in data]
        assert all(cat == "concert" for cat in categories)

    @pytest.mark.asyncio
    async def test_search_by_date_range(self, async_client: AsyncClient, admin_token: str):
        """
        Test search by date range (inclusive).
        
        Expected behavior:
        - start_date and end_date filter by event start time
        - Range is inclusive
        """
        base_date = datetime.now(timezone.utc)
        
        event1_date = base_date + timedelta(days=10)
        event2_date = base_date + timedelta(days=20)
        event3_date = base_date + timedelta(days=30)
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "DATE-EARLY",
                "name": "Early Event",
                "venue": "Venue",
                "category": "event",
                "starts_at": event1_date.isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "DATE-MIDDLE",
                "name": "Middle Event",
                "venue": "Venue",
                "category": "event",
                "starts_at": event2_date.isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "DATE-LATE",
                "name": "Late Event",
                "venue": "Venue",
                "category": "event",
                "starts_at": event3_date.isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        # Search for events between day 15 and day 25
        start_date = (base_date + timedelta(days=15)).date().isoformat()
        end_date = (base_date + timedelta(days=25)).date().isoformat()
        
        response = await async_client.get(
            f"/api/events/search?start_date={start_date}&end_date={end_date}"
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Should only find middle event
        codes = [e["event_code"] for e in data]
        assert "DATE-MIDDLE" in codes
        assert "DATE-EARLY" not in codes
        assert "DATE-LATE" not in codes

    @pytest.mark.asyncio
    async def test_search_by_price_range(self, async_client: AsyncClient, admin_token: str):
        """
        Test search by price range.
        
        Expected behavior:
        - min_price and max_price filter by ticket_price
        - Range is inclusive
        """
        base_date = datetime.now(timezone.utc)
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "PRICE-CHEAP",
                "name": "Cheap Event",
                "venue": "Venue",
                "category": "event",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,  # ₹10
                "seats_available": 100
            }
        )
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "PRICE-MID",
                "name": "Mid Event",
                "venue": "Venue",
                "category": "event",
                "starts_at": (base_date + timedelta(days=15)).isoformat(),
                "ticket_price": 5000,  # ₹50
                "seats_available": 100
            }
        )
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "PRICE-EXPENSIVE",
                "name": "Expensive Event",
                "venue": "Venue",
                "category": "event",
                "starts_at": (base_date + timedelta(days=20)).isoformat(),
                "ticket_price": 10000,  # ₹100
                "seats_available": 100
            }
        )
        
        # Search for events between ₹30 and ₹70 (3000-7000 paise)
        response = await async_client.get(
            "/api/events/search?min_price=3000&max_price=7000"
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Should only find mid-priced event
        codes = [e["event_code"] for e in data]
        assert "PRICE-MID" in codes
        assert "PRICE-CHEAP" not in codes
        assert "PRICE-EXPENSIVE" not in codes

    @pytest.mark.asyncio
    async def test_search_combined_filters(self, async_client: AsyncClient, admin_token: str):
        """
        Test search with multiple filters combined.
        
        Expected behavior:
        - All filters are applied together (AND logic)
        """
        base_date = datetime.now(timezone.utc)
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "COMBINED-MATCH",
                "name": "Rock Concert NYC",
                "venue": "Madison Square Garden",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 5000,
                "seats_available": 100
            }
        )
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "COMBINED-NOMATCH-CAT",
                "name": "Rock Festival NYC",
                "venue": "Madison Square Garden",
                "category": "festival",
                "starts_at": (base_date + timedelta(days=12)).isoformat(),
                "ticket_price": 5000,
                "seats_available": 100
            }
        )
        
        # Search with multiple filters
        response = await async_client.get(
            "/api/events/search?q=rock&venue=madison&category=concert"
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Should only find the concert
        codes = [e["event_code"] for e in data]
        assert "COMBINED-MATCH" in codes
        assert "COMBINED-NOMATCH-CAT" not in codes

    @pytest.mark.asyncio
    async def test_search_min_price_greater_than_max_returns_422(
        self, 
        async_client: AsyncClient
    ):
        """
        Test that min_price > max_price returns validation error.
        
        Expected behavior:
        - Returns 422 Unprocessable Entity
        - Error indicates invalid price range
        """
        response = await async_client.get(
            "/api/events/search?min_price=10000&max_price=5000"
        )
        
        assert response.status_code == 422
        
        error_data = response.json()
        assert "error" in error_data

    @pytest.mark.asyncio
    async def test_search_no_match_returns_empty_list(
        self, 
        async_client: AsyncClient
    ):
        """
        Test that no matches returns empty list (not 404).
        
        Expected behavior:
        - Returns 200 OK
        - Empty list in response
        """
        response = await async_client.get(
            "/api/events/search?q=nonexistentxyzabc123"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0

    @pytest.mark.asyncio
    async def test_search_case_insensitive_name(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that name search is case-insensitive.
        
        Expected behavior:
        - "CONCERT", "concert", "CoNcErT" all match
        """
        base_date = datetime.now(timezone.utc)
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "CASE-TEST",
                "name": "Summer CONCERT",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        # Search with lowercase
        response = await async_client.get("/api/events/search?q=concert")
        assert response.status_code == 200
        data = response.json()
        codes = [e["event_code"] for e in data]
        assert "CASE-TEST" in codes
        
        # Search with uppercase
        response = await async_client.get("/api/events/search?q=CONCERT")
        assert response.status_code == 200
        data = response.json()
        codes = [e["event_code"] for e in data]
        assert "CASE-TEST" in codes

    @pytest.mark.asyncio
    async def test_search_case_insensitive_venue(
        self, 
        async_client: AsyncClient, 
        admin_token: str
    ):
        """
        Test that venue search is case-insensitive.
        
        Expected behavior:
        - "GARDEN", "garden", "GaRdEn" all match
        """
        base_date = datetime.now(timezone.utc)
        
        await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "VENUE-CASE-TEST",
                "name": "Event",
                "venue": "Madison Square GARDEN",
                "category": "event",
                "starts_at": (base_date + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 100
            }
        )
        
        # Search with lowercase
        response = await async_client.get("/api/events/search?venue=garden")
        assert response.status_code == 200
        data = response.json()
        codes = [e["event_code"] for e in data]
        assert "VENUE-CASE-TEST" in codes
