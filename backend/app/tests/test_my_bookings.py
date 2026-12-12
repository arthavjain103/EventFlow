"""
Tests for GET /api/bookings/me (Authenticated).
"""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta, timezone


class TestMyBookings:

    @pytest.mark.asyncio
    async def test_returns_own_bookings_only(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        """Caller only sees their own bookings, never another user's."""
        base = datetime.now(timezone.utc)
        # Create event
        r = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "MY-BK-1",
                "name": "My Booking Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 50,
            },
        )
        event_id = r.json()["id"]

        # user books
        await async_client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"tickets": 2},
        )

        # admin books (different user)
        await async_client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"tickets": 1},
        )

        # user's /me should only return user's booking
        r = await async_client.get(
            "/api/bookings/me",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert r.status_code == 200
        data = r.json()
        assert len(data) == 1
        assert data[0]["tickets"] == 2

    @pytest.mark.asyncio
    async def test_another_users_bookings_never_appear(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        """Admin's bookings are invisible to a normal user."""
        base = datetime.now(timezone.utc)
        r = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "MY-BK-2",
                "name": "Invisible Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base + timedelta(days=10)).isoformat(),
                "ticket_price": 500,
                "seats_available": 10,
            },
        )
        event_id = r.json()["id"]

        # Only admin books
        await async_client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"tickets": 1},
        )

        # Regular user has no bookings → empty list
        r = await async_client.get(
            "/api/bookings/me",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert r.status_code == 200
        assert r.json() == []

    @pytest.mark.asyncio
    async def test_includes_cancelled_bookings_with_status(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        """Cancelled bookings appear with status='cancelled'."""
        base = datetime.now(timezone.utc)
        r = await async_client.post(
            "/api/events",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "event_code": "MY-BK-3",
                "name": "Cancel Event",
                "venue": "Venue",
                "category": "concert",
                "starts_at": (base + timedelta(days=10)).isoformat(),
                "ticket_price": 1000,
                "seats_available": 10,
            },
        )
        event_id = r.json()["id"]

        book_r = await async_client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"tickets": 1},
        )
        booking_id = book_r.json()["id"]

        # Cancel it
        await async_client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        r = await async_client.get(
            "/api/bookings/me",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert r.status_code == 200
        data = r.json()
        assert len(data) == 1
        assert data[0]["status"] == "cancelled"
        assert data[0]["cancelled_at"] is not None

    @pytest.mark.asyncio
    async def test_newest_first_ordering(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        """Bookings are returned newest first (by booked_at desc)."""
        base = datetime.now(timezone.utc)
        # Create two events
        for code, offset in [("MY-BK-ORD-A", 10), ("MY-BK-ORD-B", 20)]:
            await async_client.post(
                "/api/events",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={
                    "event_code": code,
                    "name": f"Order Event {code}",
                    "venue": "Venue",
                    "category": "concert",
                    "starts_at": (base + timedelta(days=offset)).isoformat(),
                    "ticket_price": 500,
                    "seats_available": 10,
                },
            )

        events_r = await async_client.get("/api/events")
        events = {e["event_code"]: e["id"] for e in events_r.json()}

        # Book first, then second
        r1 = await async_client.post(
            f"/api/events/{events['MY-BK-ORD-A']}/book",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"tickets": 1},
        )
        r2 = await async_client.post(
            f"/api/events/{events['MY-BK-ORD-B']}/book",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"tickets": 1},
        )

        r = await async_client.get(
            "/api/bookings/me",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert r.status_code == 200
        data = r.json()
        # Filter to just our bookings
        ids = {r1.json()["id"], r2.json()["id"]}
        mine = [b for b in data if b["id"] in ids]
        assert len(mine) == 2
        # Newest first: r2 was created after r1
        assert mine[0]["id"] == r2.json()["id"]

    @pytest.mark.asyncio
    async def test_no_token_returns_401(self, async_client: AsyncClient):
        r = await async_client.get("/api/bookings/me")
        assert r.status_code == 401

    @pytest.mark.asyncio
    async def test_empty_list_200(self, async_client: AsyncClient, user_token: str):
        """User with no bookings gets 200 empty list."""
        r = await async_client.get(
            "/api/bookings/me",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert r.status_code == 200
        assert r.json() == []
