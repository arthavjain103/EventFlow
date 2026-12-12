"""
Coverage-gap tests for branches not exercised by the main suites.

These target specific uncovered lines/branches:
- ``app/core/database.py`` real ``get_db`` commit/rollback/close paths
  (HTTP tests override ``get_db``, so the production generator itself
  was never executed).
- ``app/dependencies.py`` token edge cases: payload without ``sub``,
  and a token whose user no longer exists (also covers the
  ``AuthService.get_user_by_id`` not-found raise).
- ``app/main.py`` wrapping of plain-string HTTPException details.
- Model ``__repr__`` implementations.
- ``EventRepository.update`` returning ``None`` for a missing event
  (unreachable via the API because the service checks existence first).
- Schema validator branches: short-password length rule and the
  timezone-naïve ``starts_at`` normalisation.
- ``EventService.book_event`` already-started rejection (past events
  cannot be created through the API, so the event is inserted via the
  repository).

Note on measurement: with the default coverage tracer, lines executed
after the first SQLAlchemy ``await`` inside greenlet-spawned async code
are not recorded (a known coverage.py/greenlet blind spot), which
understates service/repository coverage. These tests were written
against the genuinely unexecuted branches identified with the
``sysmon`` tracing core, which records them correctly.
"""

import json
from datetime import UTC, datetime, timedelta
from typing import Self

import jwt
import pytest
from fastapi import HTTPException
from httpx import AsyncClient
from starlette.requests import Request

from app.core import database
from app.core.config import settings
from app.core.security import create_access_token
from app.main import http_exception_handler
from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User
from app.repositories.event_repository import EventRepository


class FakeSession:
    """Minimal stand-in for AsyncSession recording transaction calls."""

    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False
        self.closed = False

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc_info: object) -> bool:
        return False

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True

    async def close(self) -> None:
        self.closed = True


@pytest.fixture
def fake_session(monkeypatch: pytest.MonkeyPatch) -> FakeSession:
    fake = FakeSession()
    monkeypatch.setattr(database, "AsyncSessionLocal", lambda: fake)
    return fake


@pytest.mark.asyncio
async def test_get_db_commits_and_closes_on_success(fake_session: FakeSession) -> None:
    agen = database.get_db()
    session = await agen.__anext__()
    assert session is fake_session

    with pytest.raises(StopAsyncIteration):
        await agen.__anext__()

    assert fake_session.committed is True
    assert fake_session.rolled_back is False
    assert fake_session.closed is True


@pytest.mark.asyncio
async def test_get_db_rolls_back_closes_and_reraises_on_error(
    fake_session: FakeSession,
) -> None:
    agen = database.get_db()
    await agen.__anext__()

    with pytest.raises(RuntimeError, match="boom"):
        await agen.athrow(RuntimeError("boom"))

    assert fake_session.committed is False
    assert fake_session.rolled_back is True
    assert fake_session.closed is True


@pytest.mark.asyncio
async def test_token_without_sub_claim_returns_401(async_client: AsyncClient) -> None:
    token = jwt.encode(
        {"role": "user", "exp": datetime.now(UTC) + timedelta(minutes=5)},
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    response = await async_client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401
    error = response.json()["error"]
    assert error["code"] == "INVALID_TOKEN"
    assert error["message"] == "Invalid authentication token"


@pytest.mark.asyncio
async def test_token_for_nonexistent_user_returns_401(async_client: AsyncClient) -> None:
    token = create_access_token(user_id=999999, role="user")
    response = await async_client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401
    error = response.json()["error"]
    assert error["code"] == "INVALID_TOKEN"
    assert error["message"] == "User not found"


@pytest.mark.asyncio
async def test_string_detail_http_exception_is_wrapped_in_error_envelope() -> None:
    # Unit-tests the else branch of main.http_exception_handler: routing
    # 404s bypass exception handlers in Starlette, and every endpoint in
    # this codebase raises dict details, so a plain-string detail (e.g.
    # from a future endpoint) can only be exercised by calling the
    # handler directly. The wrapped envelope must keep the status code.
    request = Request({"type": "http", "method": "GET", "path": "/"})
    response = await http_exception_handler(
        request, HTTPException(status_code=418, detail="I'm a teapot")
    )

    assert response.status_code == 418
    assert json.loads(response.body) == {
        "error": {"code": "ERROR", "message": "I'm a teapot"}
    }


def test_model_reprs() -> None:
    assert repr(User(email="a@example.com", role="user")) == (
        "<User(id=None, email=a@example.com, role=user)>"
    )
    assert repr(Event(event_code="EV-1", name="Demo")) == (
        "<Event(id=None, event_code=EV-1, name=Demo)>"
    )
    assert repr(Booking(user_id=1, event_id=2, tickets=3)) == (
        "<Booking(id=None, user_id=1, event_id=2, tickets=3)>"
    )


@pytest.mark.asyncio
async def test_repository_update_missing_event_returns_none(db_session) -> None:
    repo = EventRepository(db_session)
    result = await repo.update(
        999999,
        event_code="MISSING-1",
        name="Missing",
        venue="Nowhere",
        category="Concerts",
        starts_at=datetime.now(UTC) + timedelta(days=1),
        ticket_price=100,
        seats_available=10,
    )

    assert result is None


@pytest.mark.asyncio
async def test_register_short_password_rejected_for_length(
    async_client: AsyncClient,
) -> None:
    # Satisfies every character-class rule but is only 4 characters long,
    # isolating the minimum-length branch of the password validator.
    response = await async_client.post(
        "/api/auth/register",
        json={
            "name": "Short Pass",
            "email": "short-pass@example.com",
            "password": "Ab1!",
        },
    )

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert "at least 8 characters" in error["message"]


@pytest.mark.asyncio
async def test_admin_create_event_with_naive_starts_at(
    async_client: AsyncClient, admin_token: str
) -> None:
    # No timezone offset in the string: the validator must attach UTC.
    response = await async_client.post(
        "/api/events",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "event_code": "NAIVE-TS-1",
            "name": "Naive Timestamp Event",
            "venue": "Somewhere",
            "category": "Concerts",
            "starts_at": "2030-06-01T10:00:00",
            "ticket_price": 1000,
            "seats_available": 10,
        },
    )

    assert response.status_code == 201, response.text
    assert response.json()["starts_at"].startswith("2030-06-01T10:00:00")


@pytest.mark.asyncio
async def test_book_past_event_rejected_and_seats_unchanged(
    async_client: AsyncClient, user_token: str, db_session
) -> None:
    # Inserted via the repository because the API correctly refuses to
    # create events that start in the past.
    repo = EventRepository(db_session)
    event = await repo.create(
        event_code="PAST-1",
        name="Already Started",
        venue="Somewhere",
        category="Concerts",
        starts_at=datetime.now(UTC) - timedelta(days=1),
        ticket_price=1000,
        seats_available=10,
    )
    await db_session.flush()

    response = await async_client.post(
        f"/api/events/{event.id}/book",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"tickets": 1},
    )

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "EVENT_STARTED"

    refreshed = await repo.get_by_id(event.id, include_deleted=True)
    assert refreshed is not None
    assert refreshed.seats_available == 10
