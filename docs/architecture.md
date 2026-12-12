# EventFlow Architecture Document

## 1. System Overview

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              EVENTFLOW ARCHITECTURE                                  │
└─────────────────────────────────────────────────────────────────────────────────────┘


    ┌──────────────────────────┐
    │      FRONTEND            │
    │   (React + Vite)         │
    │                          │
    │  ┌────────────────────┐  │
    │  │  Pages/Routes      │  │
    │  │  - Login/Register  │  │
    │  │  - Event Search    │  │
    │  │  - Event Detail    │  │
    │  │  - Booking Flow    │  │
    │  │  - My Tickets      │  │
    │  │  - Admin Dashboard │  │
    │  └────────────────────┘  │
    │                          │
    │  ┌────────────────────┐  │
    │  │  State Management  │  │
    │  │  - Auth Context    │  │
    │  │  - API Client      │  │
    │  │  - React Query     │  │
    │  └────────────────────┘  │
    │                          │
    │  Tailwind CSS            │
    └────────────┬─────────────┘
                 │
                 │ HTTP/JSON (JWT Bearer Token)
                 │
                 ▼
    ┌───────────────────────────────────────────────────────────────────────┐
    │                        BACKEND API                                     │
    │                       (FastAPI)                                        │
    │                                                                        │
    │  ┌──────────────────────────────────────────────────────────────┐    │
    │  │                    ROUTERS (API Layer)                        │    │
    │  │  - /auth/register                                             │    │
    │  │  - /auth/login                                                │    │
    │  │  - /events (GET: search with filters, POST: admin create)    │    │
    │  │  - /events/{id} (GET/PUT/DELETE: admin only)                 │    │
    │  │  - /bookings (POST: create, GET: user's bookings)            │    │
    │  │  - /bookings/{id}/cancel (POST: cancel booking)              │    │
    │  │  - /bookings/{id}/add-seats (POST: add more seats)           │    │
    │  │  - /tickets/{id}/verify (POST: QR verification)              │    │
    │  │                                                               │    │
    │  │  Middleware: JWT Auth, CORS, Rate Limiting                   │    │
    │  └────────────────────┬──────────────────────────────────────────┘    │
    │                       │                                                │
    │                       ▼                                                │
    │  ┌──────────────────────────────────────────────────────────────┐    │
    │  │                   SERVICES (Business Logic)                   │    │
    │  │  - AuthService                                                │    │
    │  │    • register(email, password) → hash with Argon2            │    │
    │  │    • login(email, password) → verify + generate JWT          │    │
    │  │    • role-based access control checks                        │    │
    │  │                                                               │    │
    │  │  - EventService                                               │    │
    │  │    • create_event(admin_only)                                │    │
    │  │    • search_events(filters: name, venue, category, dates,    │    │
    │  │                    price_range)                               │    │
    │  │    • update/delete_event(admin_only, soft delete)            │    │
    │  │                                                               │    │
    │  │  - BookingService ⚠️ CONCURRENCY CRITICAL                     │    │
    │  │    • create_booking()                                         │    │
    │  │      1. Atomic UPDATE events WHERE seats_available >= n      │    │
    │  │      2. If success: INSERT booking + INSERT outbox_event     │    │
    │  │      3. Transaction commit (all-or-nothing)                  │    │
    │  │    • cancel_booking()                                         │    │
    │  │      1. UPDATE booking SET status='cancelled'                │    │
    │  │      2. UPDATE events SET seats_available += tickets         │    │
    │  │    • add_seats() (same atomic pattern)                       │    │
    │  │                                                               │    │
    │  │  - TicketService                                              │    │
    │  │    • generate_qr_token(booking_id) → HMAC-SHA256             │    │
    │  │    • verify_ticket(qr_token) → check hash + scan status      │    │
    │  └────────────────────┬──────────────────────────────────────────┘    │
    │                       │                                                │
    │                       ▼                                                │
    │  ┌──────────────────────────────────────────────────────────────┐    │
    │  │               REPOSITORIES (Data Access Layer)                │    │
    │  │  - UserRepository (CRUD for users table)                      │    │
    │  │  - EventRepository (CRUD + search queries)                    │    │
    │  │  - BookingRepository (CRUD + user/event lookups)              │    │
    │  │  - TicketRepository (CRUD + QR token queries)                 │    │
    │  │                                                               │    │
    │  │  All repos use SQLAlchemy 2.0 AsyncSession                    │    │
    │  └────────────────────┬──────────────────────────────────────────┘    │
    │                       │                                                │
    │                       ▼                                                │
    │  ┌──────────────────────────────────────────────────────────────┐    │
    │  │                 MODELS (SQLAlchemy ORM)                       │    │
    │  │  - User (id, email, password_hash, role)                      │    │
    │  │  - Event (id, event_code, name, venue, starts_at,             │    │
    │  │           ticket_price, seats_available)                      │    │
    │  │  - Booking (id, user_id, event_id, tickets, total_price,      │    │
    │  │             status, booked_at, cancelled_at)                  │    │
    │  │  - Ticket (booking_id, qr_token, is_scanned)                  │    │
    │  │  - IdempotencyKey (key, user_id, response_body)               │    │
    │  │  - OutboxEvent (aggregate_id, event_type, payload)            │    │
    │  └───────────────────────────────────────────────────────────────┘    │
    └────────────┬───────────────────────────────────────────────────────────┘
                 │
                 │ SQLAlchemy 2.0 (async) + Alembic Migrations
                 │
                 ▼
    ┌───────────────────────────────────────────────────────────────────────┐
    │                     POSTGRESQL DATABASE                                │
    │                                                                        │
    │  Tables: users, events, bookings, tickets,                            │
    │          idempotency_keys, outbox_events                              │
    │                                                                        │
    │  Constraints:                                                          │
    │    - FK: bookings.user_id → users.id (ON DELETE RESTRICT)             │
    │    - FK: bookings.event_id → events.id (ON DELETE RESTRICT)           │
    │    - CHECK: seats_available >= 0 (prevent overselling)                │
    │    - CHECK: ticket_price >= 0                                          │
    │    - UNIQUE: users.email, events.event_code                            │
    │                                                                        │
    │  Indexes:                                                              │
    │    - idx_events_name_trgm (fuzzy search)                              │
    │    - idx_events_category_starts_at (filter upcoming events)           │
    │    - idx_events_ticket_price (price range filter)                     │
    │    - idx_bookings_user_id (user's booking history)                    │
    │                                                                        │
    │  Concurrency: Row-level locking via UPDATE ... WHERE                  │
    └───────────────────────────────────────────────────────────────────────┘


    ┌───────────────────────────────────────────────────────────────────────┐
    │                      OPTIONAL SERVICES                                 │
    │                                                                        │
    │  ┌────────────────────┐         ┌────────────────────┐               │
    │  │   REDIS (Cache)    │         │   CELERY (Tasks)   │               │
    │  │                    │         │                    │               │
    │  │  - Session store   │◀────────│  - Email sending   │               │
    │  │  - Rate limit      │         │  - Outbox polling  │               │
    │  │    counters        │         │  - Analytics jobs  │               │
    │  │  - Idempotency     │         │                    │               │
    │  │    cache (24h TTL) │         │  Worker reads      │               │
    │  │                    │         │  outbox_events     │               │
    │  └────────────────────┘         │  WHERE processed_  │               │
    │                                 │  at IS NULL        │               │
    │  NOT REQUIRED FOR CORE          └────────────────────┘               │
    │  BOOKING FLOW                                                          │
    │  (booking must work without Redis/Celery)                             │
    └───────────────────────────────────────────────────────────────────────┘


    ┌───────────────────────────────────────────────────────────────────────┐
    │                        CI/CD PIPELINE                                  │
    │                     (GitHub Actions)                                   │
    │                                                                        │
    │  On Push to main:                                                      │
    │    1. Lint (ruff, eslint)                                             │
    │    2. Type Check (mypy, TypeScript)                                   │
    │    3. Test (pytest + Testcontainers)                                  │
    │       - Spin up real PostgreSQL in Docker                             │
    │       - Run migrations with Alembic                                   │
    │       - Execute integration tests                                     │
    │       - Assert: 5 seats + 20 parallel requests = 5 succeed            │
    │    4. Build (Docker images)                                           │
    │    5. Deploy (Docker Compose to staging/prod)                         │
    │                                                                        │
    │  Environment Variables:                                                │
    │    - DATABASE_URL, JWT_SECRET_KEY, ARGON2_PARAMS                      │
    └───────────────────────────────────────────────────────────────────────┘


┌────────────────────────────────────────────────────────────────────────────┐
│                           KEY DESIGN DECISIONS                              │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  1. CONCURRENCY: Atomic UPDATE ... WHERE (single query, no race conditions) │
│                                                                             │
│  2. IDEMPOTENCY: Client sends UUID in Idempotency-Key header               │
│     → Backend caches response for 24h to handle retries                    │
│                                                                             │
│  3. TRANSACTIONAL OUTBOX: All events written to outbox_events in same      │
│     transaction as booking → guarantees exactly-once publishing            │
│                                                                             │
│  4. SOFT DELETE: Events have deleted_at column → bookings stay valid       │
│                                                                             │
│  5. PRICE IMMUTABILITY: total_price stored in bookings at booking time     │
│     → prevents disputes if event price changes later                       │
│                                                                             │
│  6. JWT + ARGON2: Stateless auth with memory-hard password hashing         │
│                                                                             │
│  7. TDD: Red-Green-Refactor with Testcontainers for real DB tests          │
│                                                                             │
└────────────────────────────────────────────────────────────────────────────┘
```

### Component Details

**Frontend (React + Vite + Tailwind)**

- SPA with client-side routing
- JWT stored in httpOnly cookie or localStorage (security consideration)
- API client with automatic token refresh
- Responsive design with Tailwind utility classes

**Backend (FastAPI)**

- Async/await throughout (non-blocking I/O)
- Pydantic schemas for request/response validation
- Automatic OpenAPI docs at `/docs`
- Dependency injection for database sessions

**Database (PostgreSQL + SQLAlchemy 2.0)**

- ACID transactions for booking integrity
- Row-level locking for concurrency control
- Alembic for schema versioning
- Connection pooling (asyncpg driver)

**Auth (JWT + Argon2)**

- Access token (15min expiry) + Refresh token (7 days)
- Role-based access: `user` vs `admin`
- Password hashing with Argon2id (memory=64MB, time=3, parallelism=4)

**Testing (Pytest + Testcontainers)**

- Real PostgreSQL container for integration tests
- Async test fixtures with pytest-asyncio
- Test isolation: each test gets fresh DB state
- Concurrency tests: spawn 20 parallel requests, assert exactly 5 succeed

**CI/CD (GitHub Actions + Docker Compose)**

- Matrix builds (Python 3.11, 3.12)
- Parallel test execution
- Docker layer caching for fast builds
- Blue-green deployment strategy

---

## 2. Backend Layered Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Routers                               │
│         (HTTP handlers, request validation, auth)           │
│                    API Layer / Controllers                   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                       Services                               │
│       (Business logic, orchestration, transactions)          │
│                    Business Logic Layer                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      Repositories                            │
│        (Data access, queries, CRUD operations)              │
│                    Data Access Layer                         │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                        Models                                │
│     (SQLAlchemy models, Pydantic schemas, DB tables)        │
│                    Data Model Layer                          │
└─────────────────────────────────────────────────────────────┘
```

### Layer Responsibilities

| Layer            | Responsibility                                                                           | Why Separate?                                                                                              |
| ---------------- | ---------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| **Routers**      | Handle HTTP requests/responses, validate input via Pydantic, enforce auth, call services | Isolates HTTP concerns from business logic; easier to change API contract without touching core logic      |
| **Services**     | Business rules, orchestrate repositories, manage transactions, handle concurrency        | Single place for domain logic; testable without HTTP layer; reusable across different interfaces           |
| **Repositories** | Abstract database operations, build queries, return domain objects                       | Decouples service layer from SQLAlchemy details; enables swapping databases; simplifies testing with mocks |
| **Models**       | Define SQLAlchemy ORM models and Pydantic schemas for validation                         | Centralized data definitions; type safety; automatic OpenAPI docs from Pydantic                            |

### Dependency Flow

- Routers depend on Services (never Repositories directly)
- Services depend on Repositories
- Repositories depend on Models
- **No upward dependencies** — layers only call downward

---

## 3. Stack Decisions

| Component             | Choice                          | Why                                                                                         | Rejected Alternative          | Why Rejected                                                                  |
| --------------------- | ------------------------------- | ------------------------------------------------------------------------------------------- | ----------------------------- | ----------------------------------------------------------------------------- |
| **Backend Framework** | FastAPI                         | Async support built-in, automatic OpenAPI docs, Pydantic integration, type hints everywhere | Flask                         | Sync-only, no built-in validation, requires extensions for everything         |
| **ORM**               | SQLAlchemy 2.0                  | Async support, type-safe with `Mapped[]`, powerful query builder, mature ecosystem          | Django ORM                    | Tied to Django, no async, less flexible for complex queries                   |
| **Password Hashing**  | Argon2                          | Winner of PHC (2015), memory-hard (GPU/ASIC resistant), configurable parameters             | bcrypt                        | Slower, less resistant to GPU attacks, won PHC in 2015 but Argon2 won overall |
| **Authentication**    | JWT                             | Stateless, scalable, works well with microservices, carries claims                          | Session cookies               | Requires server-side session storage, harder to scale horizontally            |
| **Database**          | PostgreSQL                      | ACID compliance, row-level locking, JSON support, excellent concurrency handling            | MySQL                         | Weaker consistency guarantees, fewer isolation levels, less robust locking    |
| **Testing**           | Pytest + HTTPX + Testcontainers | Async test support, fixtures, real DB in Docker for integration tests                       | unittest + mocks              | No async, verbose, mocking DB hides real issues                               |
| **Migrations**        | Alembic                         | SQLAlchemy-native, auto-generate migrations, version control for DB schema                  | Django migrations             | Requires Django, less flexible                                                |
| **Frontend**          | React + Vite                    | Component-based, huge ecosystem, fast HMR with Vite, TypeScript support                     | Vue                           | Smaller ecosystem, less familiar to most devs on team                         |
| **Styling**           | Tailwind CSS                    | Utility-first, no context switching, consistent design system, small bundle size            | CSS-in-JS (styled-components) | Runtime overhead, larger bundles, harder to debug                             |
| **CI/CD**             | GitHub Actions                  | Native GitHub integration, matrix builds, reusable workflows, marketplace                   | Jenkins                       | Self-hosted, more maintenance, steeper learning curve                         |

---

## 4. Concurrency Strategy for Booking

### The Problem

5 seats available, 20 parallel booking requests → exactly 5 must succeed, zero overselling.

### Options Compared

#### Option A: `SELECT ... FOR UPDATE`

```sql
BEGIN;
SELECT seats_available FROM events WHERE id = 1 FOR UPDATE;
-- Check availability in application
UPDATE events SET seats_available = seats_available - 1 WHERE id = 1;
COMMIT;
```

| Pros                          | Cons                               |
| ----------------------------- | ---------------------------------- |
| Simple to understand          | Two database round trips           |
| Explicit locking              | Lock held during application logic |
| Works with complex validation | Higher contention under load       |

#### Option B: Atomic `UPDATE ... WHERE`

```sql
UPDATE events
SET seats_available = seats_available - 1
WHERE id = 1 AND seats_available >= 1;
-- Check rows affected to know if it succeeded
```

| Pros                           | Cons                                               |
| ------------------------------ | -------------------------------------------------- |
| Single query, fast             | Harder for multi-row operations                    |
| No explicit lock management    | Less visibility into why it failed                 |
| Excellent for simple decrement | Requires careful RETURNING clause for seat details |

#### Option C: Optimistic Locking (Version Column)

```sql
BEGIN;
SELECT seats_available, version FROM events WHERE id = 1;
-- Check availability in application
UPDATE events
SET seats_available = seats_available - 1, version = version + 1
WHERE id = 1 AND version = <read_version>;
COMMIT;
-- If rows affected = 0, retry
```

| Pros                             | Cons                                             |
| -------------------------------- | ------------------------------------------------ |
| No long-held locks               | Requires retry logic                             |
| Good for low contention          | Fails under high contention (our case)           |
| Detects concurrent modifications | 20 parallel requests → many retries, wasted work |

### Recommendation: **Atomic `UPDATE ... WHERE` (Option B)**

**Rationale:**

1. **Single atomic operation** — the check and decrement happen in one query, eliminating race conditions
2. **No lock contention** — row-level locking is implicit and brief
3. **Scales well** — 20 requests → 5 succeed immediately, 15 fail fast with clear feedback
4. **Idempotency-friendly** — combine with idempotency keys to handle retries safely

**Implementation Pattern:**

```python
async def book_seats(event_id: int, seats: int, db: AsyncSession) -> BookingResult:
    result = await db.execute(
        update(Event)
        .where(Event.id == event_id, Event.seats_available >= seats)
        .values(seats_available = Event.seats_available - seats)
        .returning(Event.seats_available)
    )
    if result.scalar_one_or_none() is None:
        raise InsufficientSeatsError()
    # Proceed to create booking record
```

**For multi-seat bookings with seat selection:**
Use `SELECT ... FOR UPDATE SKIP LOCKED` to reserve specific seats without blocking:

```sql
INSERT INTO bookings (event_id, seat_number, user_id)
SELECT $event_id, seat_number, $user_id
FROM seats
WHERE event_id = $event_id AND seat_number = ANY($seat_numbers) AND status = 'available'
FOR UPDATE SKIP LOCKED
-- Check affected rows to confirm all seats were reserved
```

---

## 5. Risks and Open Questions

### Risks

| Risk                                                    | Impact                                       | Mitigation                                                                                              |
| ------------------------------------------------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| **Database connection pool exhaustion under high load** | Requests queue/fail                          | Configure pool limits, add connection timeout monitoring, implement circuit breaker                     |
| **JWT token revocation**                                | Compromised tokens stay valid until expiry   | Implement token blacklist in Redis (optional), keep short expiry (15min access, refresh token rotation) |
| **Transaction outbox reliability**                      | Failed event publishing → inconsistent state | Retry with exponential backoff, dead letter queue for manual review                                     |
| **QR code verification offline**                        | Counterfeit tickets                          | Store booking hash in QR, verify against DB on entry (requires connectivity)                            |
| **Alembic migration conflicts**                         | Failed deployments in parallel environments  | Always test migrations on staging first, use reversible migrations                                      |

### Open Questions

1. **Seat selection**: Should users pick specific seats, or just a quantity? Impacts locking strategy complexity.
2. **Refund policy**: How to handle partial refunds? Does cancellation re-open seats immediately or after review?
3. **Event capacity changes**: If admin increases capacity mid-event, how to handle concurrent bookings at the boundary?
4. **Multi-tenant support**: Single organization or SaaS with multiple organizers? Affects data isolation strategy.
5. **Rate limiting**: Per-user rate limits on booking endpoints to prevent abuse? What thresholds?
6. **Audit logging**: How detailed should booking history be? Legal requirements for financial records?
7. **Internationalization**: Multi-currency, timezone handling for events?

### Decisions Needed Before Implementation

- [ ] Finalize seat selection model (general admission vs reserved seating)
- [ ] Define refund/cancellation workflow
- [ ] Confirm JWT refresh strategy (rotation vs sliding window)
- [ ] Set connection pool sizes for expected load
- [ ] Determine if Redis/Celery are required for MVP or can defer
