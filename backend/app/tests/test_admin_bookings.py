"""
Admin Bookings Tests — GET /api/bookings (admin-only list with filters).

Covers: admin can list all bookings with owner email + event name,
non-admin is forbidden, search/status filters, and limit/offset pagination.
"""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta, timezone


async def _make_event(async_client: AsyncClient, admin_token: str, code: str, name: str) -> int:
    resp = await async_client.post(
        "/api/events",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "event_code": code,
            "name": name,
            "venue": "Venue",
            "category": "Concerts",
            "starts_at": (datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
            "ticket_price": 1000,
            "seats_available": 100,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _book(async_client: AsyncClient, event_id: int, token: str, tickets: int = 2) -> dict:
    resp = await async_client.post(
        f"/api/events/{event_id}/book",
        headers={"Authorization": f"Bearer {token}"},
        json={"tickets": tickets},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.mark.asyncio
async def test_admin_lists_all_bookings_with_email_and_event(
    async_client: AsyncClient, admin_token: str, user_token: str
):
    event_id = await _make_event(async_client, admin_token, "ADM-BK-1", "Admin Gala Night")
    booking = await _book(async_client, event_id, user_token)

    resp = await async_client.get(
        "/api/bookings", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 200, resp.text
    page = resp.json()
    assert page["total"] >= 1
    row = next(b for b in page["items"] if b["id"] == booking["id"])
    assert row["user_email"] == "user@example.com"
    assert row["event_name"] == "Admin Gala Night"
    assert row["status"] == "confirmed"
    assert row["total_price"] == 2000


@pytest.mark.asyncio
async def test_non_admin_cannot_list_all_bookings(
    async_client: AsyncClient, user_token: str
):
    resp = await async_client.get(
        "/api/bookings", headers={"Authorization": f"Bearer {user_token}"}
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_admin_bookings_search_status_and_pagination(
    async_client: AsyncClient, admin_token: str, user_token: str
):
    event_id = await _make_event(async_client, admin_token, "ADM-BK-2", "Searchable Summit")
    first = await _book(async_client, event_id, user_token, tickets=1)
    await _book(async_client, event_id, user_token, tickets=1)

    # Search by event name
    resp = await async_client.get(
        "/api/bookings",
        headers={"Authorization": f"Bearer {admin_token}"},
        params={"search": "searchable"},
    )
    assert resp.status_code == 200, resp.text
    page = resp.json()
    assert page["total"] == 2
    assert all(b["event_name"] == "Searchable Summit" for b in page["items"])

    # Pagination: limit=1 returns one row but the full total
    resp = await async_client.get(
        "/api/bookings",
        headers={"Authorization": f"Bearer {admin_token}"},
        params={"search": "Searchable Summit", "limit": 1, "offset": 0},
    )
    page = resp.json()
    assert page["total"] == 2
    assert len(page["items"]) == 1

    # Status filter: cancel one, then confirmed-only excludes it
    cancel_resp = await async_client.post(
        f"/api/bookings/{first['id']}/cancel",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert cancel_resp.status_code == 200, cancel_resp.text

    resp = await async_client.get(
        "/api/bookings",
        headers={"Authorization": f"Bearer {admin_token}"},
        params={"search": "Searchable Summit", "status": "confirmed"},
    )
    page = resp.json()
    assert page["total"] == 1
    assert page["items"][0]["status"] == "confirmed"
