"""
Concurrency Tests — Booking seat enforcement under real PostgreSQL.

Uses Testcontainers so each test talks to an actual Postgres instance.
Every request gets its own connection; SQLAlchemy's connection pool
ensures real concurrent UPDATE competition.

Marked `integration` — skipped unless Docker is reachable.
"""
import asyncio
import os
import pytest
import pytest_asyncio
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.pool import NullPool

from app.main import app
from app.models import Base
from app.core.database import get_db
from app.core.security import hash_password
from app.repositories.user_repository import UserRepository


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _pg_url(tc_url: str) -> str:
    """Convert testcontainers sync URL to asyncpg URL."""
    url = tc_url.replace("postgresql+psycopg2://", "postgresql+asyncpg://", 1)
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


async def _make_user(session: AsyncSession, email: str, role: str = "user") -> str:
    """Create a user and return a JWT token for them."""
    from sqlalchemy.ext.asyncio import AsyncSession as _AS
    repo = UserRepository(session)
    await repo.create(
        name=email.split("@")[0],
        email=email,
        password_hash=hash_password("TestP@ss1234"),
        role=role,
    )
    await session.flush()

    from app.core.security import create_access_token
    from sqlalchemy import select
    from app.models.user import User

    result = await session.execute(select(User).where(User.email == email))
    user = result.scalar_one()
    return create_access_token(user_id=user.id, role=user.role)


async def _create_event(
    client: AsyncClient,
    admin_token: str,
    event_code: str,
    seats: int,
    ticket_price: int = 1000,
) -> int:
    """Create an event and return its ID."""
    future = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    r = await client.post(
        "/api/events",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "event_code": event_code,
            "name": f"Event {event_code}",
            "venue": "Test Venue",
            "category": "concert",
            "starts_at": future,
            "ticket_price": ticket_price,
            "seats_available": seats,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture(scope="module")
async def pg_engine():
    """Start a Postgres container for the whole module, tear it down after."""
    # Must be set before importing testcontainers: its config reads these
    # variables when the config singleton is created.
    #
    # TC_HOST=localhost: testcontainers <= 3.7.1 misparses docker-py's
    # Windows npipe base_url ("http+docker://localnpipe") and uses
    # "localnpipe" as the database host, so its readiness ping retries a
    # non-existent hostname until timeout -- even though Postgres is up and
    # the mapped port works. Fixed upstream in 4.x (issue #415); TC_HOST is
    # harmless there. setdefault() respects a caller-provided value (e.g.
    # DinD setups exposing the port on a gateway IP).
    #
    # TESTCONTAINERS_RYUK_DISABLED=true: on Docker Desktop/Windows,
    # testcontainers 4.15's Ryuk reaper usually fails its mapped-port query
    # right after start ("Port mapping ... port 8080 is not available";
    # measured 4 of 6 fresh-process starts). Ryuk only reclaims containers
    # after a hard process kill; the try/finally below removes this
    # container on every in-process failure path.
    os.environ.setdefault("TC_HOST", "localhost")
    os.environ.setdefault("TESTCONTAINERS_RYUK_DISABLED", "true")

    try:
        from testcontainers.community.postgres import PostgresContainer
    except ImportError:  # testcontainers < 4.x import layout
        from testcontainers.postgres import PostgresContainer

    pg = PostgresContainer("postgres:16-alpine")
    engine = None
    try:
        # Explicit start() inside try/finally: with the `with` form, a failure
        # inside start() (invoked from __enter__) skips __exit__ and leaks the
        # container. Here stop() below runs after tests, on start failure,
        # and on teardown failure alike.
        pg.start()
        url = _pg_url(pg.get_connection_url(host="localhost"))
        # NullPool: pooled asyncpg connections are bound to the event loop
        # that created them, but this module-scoped engine also serves
        # function-scoped tests on different loops -- reusing a pooled
        # connection across loops fails with asyncpg InterfaceError
        # ("another operation is in progress" / Future attached to a
        # different loop). NullPool opens a fresh connection per checkout
        # on the current loop and closes it on return; concurrent requests
        # still get separate sessions/connections (see pg_client below).
        engine = create_async_engine(url, poolclass=NullPool, echo=False)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        yield engine
    finally:
        if engine is not None:
            try:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.drop_all)
            except Exception:
                pass  # container removal below is the real cleanup
            try:
                await engine.dispose()
            except Exception:
                pass
        if getattr(pg, "_container", None) is not None:
            try:
                pg.stop()
            except Exception:
                pass  # already removed, or never started successfully


@pytest_asyncio.fixture
async def pg_session(pg_engine):
    """Fresh session per test, rolled back after."""
    factory = async_sessionmaker(pg_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def pg_client(pg_engine, pg_session):
    """
    HTTP client whose get_db yields a **new** session per request — critical
    for real concurrent lock competition.
    """
    factory = async_sessionmaker(pg_engine, class_=AsyncSession, expire_on_commit=False)

    async def _get_db():
        # Mirror app.core.database.get_db: commit on success, rollback on
        # error. Without this, writes relying on get_db to commit (e.g.
        # event creation, whose service does not commit) are rolled back
        # when the per-request session closes and later requests 404.
        async with factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = _get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client, pg_session          # also yield the session for setup
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.integration
@pytest.mark.asyncio
async def test_20_requests_5_seats_exactly_5_succeed(pg_client):
    """
    Hard-rule: 20 concurrent 1-ticket requests against 5-seat event.
    Exactly 5 must get 201; exactly 15 must get 409.
    seats_available must be 0 afterwards. Exactly 5 booking rows.
    Run 10 times to prove non-flakiness.
    """
    client, session = pg_client

    admin_token = await _make_user(session, "admin_c1@test.com", "admin")
    await session.commit()

    event_id = await _create_event(client, admin_token, "CONC-5SEATS", seats=5)

    # Create 20 distinct users
    user_tokens = []
    for i in range(20):
        tok = await _make_user(session, f"conc_user_{i}@test.com")
        user_tokens.append(tok)
    await session.commit()

    for run in range(10):
        # Reset seats to 5 for each run
        from sqlalchemy import text
        async with session.begin():
            await session.execute(
                text("UPDATE events SET seats_available = 5 WHERE id = :id"),
                {"id": event_id},
            )
            await session.execute(
                text("DELETE FROM bookings WHERE event_id = :id"),
                {"id": event_id},
            )

        async def book(token: str):
            return await client.post(
                f"/api/events/{event_id}/book",
                headers={"Authorization": f"Bearer {token}"},
                json={"tickets": 1},
            )

        responses = await asyncio.gather(*[book(t) for t in user_tokens])
        statuses = [r.status_code for r in responses]

        ok  = statuses.count(201)
        conflict = statuses.count(409)
        other = [s for s in statuses if s not in (201, 409)]

        print(f"Run {run+1}: 201={ok}, 409={conflict}, other={other}")
        assert ok == 5,  f"Run {run+1}: expected 5×201, got {ok}"
        assert conflict == 15, f"Run {run+1}: expected 15×409, got {conflict}"
        assert other == [],    f"Run {run+1}: unexpected statuses {other}"

    # Verify final DB state after all runs
    from sqlalchemy import text
    res = await session.execute(
        text("SELECT seats_available FROM events WHERE id = :id"), {"id": event_id}
    )
    seats = res.scalar_one()
    assert seats == 0, f"seats_available should be 0, got {seats}"

    res2 = await session.execute(
        text("SELECT COUNT(*) FROM bookings WHERE event_id = :id"), {"id": event_id}
    )
    booking_count = res2.scalar_one()
    assert booking_count == 5, f"expected 5 bookings, got {booking_count}"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_4_requests_3_tickets_10_seats_exactly_3_succeed(pg_client):
    """
    Variant: 10 seats, 4 concurrent requests of 3 tickets.
    floor(10/3)=3 should succeed; 1 fails with 409.
    seats_available should be 10 - 9 = 1 afterwards.
    Run 10 times.
    """
    client, session = pg_client

    admin_token = await _make_user(session, "admin_c2@test.com", "admin")
    await session.commit()

    event_id = await _create_event(client, admin_token, "CONC-10SEATS", seats=10)

    user_tokens = []
    for i in range(4):
        tok = await _make_user(session, f"conc3_user_{i}@test.com")
        user_tokens.append(tok)
    await session.commit()

    for run in range(10):
        from sqlalchemy import text
        async with session.begin():
            await session.execute(
                text("UPDATE events SET seats_available = 10 WHERE id = :id"),
                {"id": event_id},
            )
            await session.execute(
                text("DELETE FROM bookings WHERE event_id = :id"),
                {"id": event_id},
            )

        async def book3(token: str):
            return await client.post(
                f"/api/events/{event_id}/book",
                headers={"Authorization": f"Bearer {token}"},
                json={"tickets": 3},
            )

        responses = await asyncio.gather(*[book3(t) for t in user_tokens])
        statuses = [r.status_code for r in responses]

        ok  = statuses.count(201)
        conflict = statuses.count(409)
        other = [s for s in statuses if s not in (201, 409)]

        print(f"Run {run+1}: 201={ok}, 409={conflict}, other={other}")
        assert ok == 3,       f"Run {run+1}: expected 3×201, got {ok}"
        assert conflict == 1, f"Run {run+1}: expected 1×409, got {conflict}"
        assert other == [],   f"Run {run+1}: unexpected statuses {other}"

    from sqlalchemy import text
    res = await session.execute(
        text("SELECT seats_available FROM events WHERE id = :id"), {"id": event_id}
    )
    assert res.scalar_one() == 1

    res2 = await session.execute(
        text("SELECT COUNT(*) FROM bookings WHERE event_id = :id"), {"id": event_id}
    )
    assert res2.scalar_one() == 3
