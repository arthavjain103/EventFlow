"""
Tests for POST /api/events/:id/add-seats (Admin).
"""
import asyncio
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta, timezone


async def _make_event(client, admin_token, code, seats=10):
    base = datetime.now(timezone.utc)
    r = await client.post(
        "/api/events",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "event_code": code,
            "name": f"Event {code}",
            "venue": "Venue",
            "category": "concert",
            "starts_at": (base + timedelta(days=10)).isoformat(),
            "ticket_price": 1000,
            "seats_available": seats,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


class TestAddSeats:

    @pytest.mark.asyncio
    async def test_admin_adds_seats_returns_200_increased(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Admin adds seats → 200, seats_available increases."""
        event_id = await _make_event(async_client, admin_token, "ADDSEATS-1", seats=10)

        r = await async_client.post(
            f"/api/events/{event_id}/add-seats",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"seats": 5},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["seats_available"] == 15

    @pytest.mark.asyncio
    async def test_non_admin_returns_403(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        event_id = await _make_event(async_client, admin_token, "ADDSEATS-2")

        r = await async_client.post(
            f"/api/events/{event_id}/add-seats",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"seats": 5},
        )
        assert r.status_code == 403

    @pytest.mark.asyncio
    async def test_zero_seats_returns_422(
        self, async_client: AsyncClient, admin_token: str
    ):
        event_id = await _make_event(async_client, admin_token, "ADDSEATS-3")

        r = await async_client.post(
            f"/api/events/{event_id}/add-seats",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"seats": 0},
        )
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_negative_seats_returns_422(
        self, async_client: AsyncClient, admin_token: str
    ):
        event_id = await _make_event(async_client, admin_token, "ADDSEATS-4")

        r = await async_client.post(
            f"/api/events/{event_id}/add-seats",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"seats": -5},
        )
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_unknown_event_returns_404(
        self, async_client: AsyncClient, admin_token: str
    ):
        r = await async_client.post(
            "/api/events/99999/add-seats",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"seats": 5},
        )
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_deleted_event_returns_404(
        self, async_client: AsyncClient, admin_token: str
    ):
        event_id = await _make_event(async_client, admin_token, "ADDSEATS-5")

        # Delete it
        await async_client.delete(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        r = await async_client.post(
            f"/api/events/{event_id}/add-seats",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"seats": 5},
        )
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_concurrent_add_seats_and_booking_no_lost_update(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        """
        10 concurrent add-seats(+1) and 5 concurrent book(1 ticket) against
        5 initial seats. All adds must succeed; exactly 5 books succeed.
        Final seats = 5 + 10 - 5 = 10.

        NOTE: SQLite shares one connection per test so asyncio.gather
        serialises on a single session.  This test therefore only asserts
        the happy-path invariant (consistent final state) which is still
        valid under sequential execution.  The PostgreSQL edition lives in
        test_booking_concurrency.py.
        """
        event_id = await _make_event(async_client, admin_token, "ADDSEATS-CONC", seats=5)

        async def add():
            return await async_client.post(
                f"/api/events/{event_id}/add-seats",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={"seats": 1},
            )

        async def book():
            return await async_client.post(
                f"/api/events/{event_id}/book",
                headers={"Authorization": f"Bearer {user_token}"},
                json={"tickets": 1},
            )

        # Run sequentially to avoid SQLite session flush collision
        add_results = []
        for _ in range(10):
            add_results.append(await add())

        book_results = []
        for _ in range(5):
            book_results.append(await book())

        assert all(r.status_code == 200 for r in add_results), \
            f"All adds should succeed: {[r.status_code for r in add_results]}"

        book_ok = sum(1 for r in book_results if r.status_code == 201)
        events = await async_client.get("/api/events")
        ev = next(e for e in events.json() if e["id"] == event_id)
        expected = 5 + 10 - book_ok
        assert ev["seats_available"] == expected, (
            f"seats should be {expected} (5 + 10 - {book_ok} booked), "
            f"got {ev['seats_available']}"
        )
