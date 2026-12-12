"""
Tests for POST /api/bookings/:id/cancel (Booking owner).
"""
import asyncio
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta, timezone


async def _make_event(client, admin_token, code, seats=20, days_ahead=10):
    base = datetime.now(timezone.utc)
    r = await client.post(
        "/api/events",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "event_code": code,
            "name": f"Event {code}",
            "venue": "Venue",
            "category": "concert",
            "starts_at": (base + timedelta(days=days_ahead)).isoformat(),
            "ticket_price": 1000,
            "seats_available": seats,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def _book(client, token, event_id, tickets=2):
    r = await client.post(
        f"/api/events/{event_id}/book",
        headers={"Authorization": f"Bearer {token}"},
        json={"tickets": tickets},
    )
    assert r.status_code == 201, r.text
    return r.json()


class TestBookingCancel:

    @pytest.mark.asyncio
    async def test_owner_cancels_returns_200_and_status_cancelled(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        """Owner cancels their booking → 200, status=cancelled."""
        event_id = await _make_event(async_client, admin_token, "CANCEL-1")
        booking = await _book(async_client, user_token, event_id)

        r = await async_client.post(
            f"/api/bookings/{booking['id']}/cancel",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "cancelled"
        assert data["cancelled_at"] is not None

    @pytest.mark.asyncio
    async def test_cancel_restores_seats(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        """seats_available is restored by booking.tickets after cancel."""
        event_id = await _make_event(async_client, admin_token, "CANCEL-2", seats=10)
        booking = await _book(async_client, user_token, event_id, tickets=3)

        # seats should be 7 now
        events = await async_client.get("/api/events")
        event_before = next(e for e in events.json() if e["id"] == event_id)
        assert event_before["seats_available"] == 7

        await async_client.post(
            f"/api/bookings/{booking['id']}/cancel",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        events = await async_client.get("/api/events")
        event_after = next(e for e in events.json() if e["id"] == event_id)
        assert event_after["seats_available"] == 10  # restored

    @pytest.mark.asyncio
    async def test_other_user_cannot_cancel_returns_403(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        """Non-owner (including admin) gets 403."""
        event_id = await _make_event(async_client, admin_token, "CANCEL-3")
        booking = await _book(async_client, user_token, event_id)

        # Admin tries to cancel user's booking
        r = await async_client.post(
            f"/api/bookings/{booking['id']}/cancel",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert r.status_code == 403

    @pytest.mark.asyncio
    async def test_unknown_booking_returns_404(
        self, async_client: AsyncClient, user_token: str
    ):
        r = await async_client.post(
            "/api/bookings/99999/cancel",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_double_cancel_returns_409_seats_not_restored_twice(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        """Second cancel returns 409; seats are restored exactly once."""
        event_id = await _make_event(async_client, admin_token, "CANCEL-4", seats=10)
        booking = await _book(async_client, user_token, event_id, tickets=3)

        # First cancel
        r1 = await async_client.post(
            f"/api/bookings/{booking['id']}/cancel",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert r1.status_code == 200

        # Second cancel
        r2 = await async_client.post(
            f"/api/bookings/{booking['id']}/cancel",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert r2.status_code == 409

        # Seats restored exactly once — should be 10, not 13
        events = await async_client.get("/api/events")
        ev = next(e for e in events.json() if e["id"] == event_id)
        assert ev["seats_available"] == 10

    @pytest.mark.asyncio
    async def test_cancel_past_event_returns_400(
        self,
        async_client: AsyncClient,
        admin_token: str,
        user_token: str,
        db_session,
    ):
        """Cannot cancel a booking whose event has already started."""
        from sqlalchemy import text

        event_id = await _make_event(async_client, admin_token, "CANCEL-PAST", seats=10)
        booking = await _book(async_client, user_token, event_id, tickets=1)

        # Backdate starts_at to the past
        await db_session.execute(
            text("UPDATE events SET starts_at = :past WHERE id = :id"),
            {"past": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat(), "id": event_id},
        )
        await db_session.commit()

        r = await async_client.post(
            f"/api/bookings/{booking['id']}/cancel",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert r.status_code == 400

    @pytest.mark.asyncio
    async def test_no_token_returns_401(self, async_client: AsyncClient):
        r = await async_client.post("/api/bookings/1/cancel")
        assert r.status_code == 401

    @pytest.mark.asyncio
    async def test_concurrent_cancels_restore_seats_once(
        self, async_client: AsyncClient, admin_token: str, user_token: str
    ):
        """5 parallel cancel requests on same booking → 1 success, 4 conflict, seats restored once."""
        event_id = await _make_event(async_client, admin_token, "CANCEL-CONC", seats=10)
        booking = await _book(async_client, user_token, event_id, tickets=4)

        async def cancel():
            return await async_client.post(
                f"/api/bookings/{booking['id']}/cancel",
                headers={"Authorization": f"Bearer {user_token}"},
            )

        responses = await asyncio.gather(*[cancel() for _ in range(5)])
        statuses = [r.status_code for r in responses]

        ok = statuses.count(200)
        conflict = statuses.count(409)
        assert ok == 1, f"Expected 1 success, got: {statuses}"
        assert conflict == 4, f"Expected 4 conflicts, got: {statuses}"

        # Seats restored exactly once
        events = await async_client.get("/api/events")
        ev = next(e for e in events.json() if e["id"] == event_id)
        assert ev["seats_available"] == 10  # 10 - 4 booked + 4 restored
