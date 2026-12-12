# EventFlow Implementation Plan (TDD)

**Source specs:** docs/architecture.md, docs/database-design.md

## Overview

Build EventFlow backend following strict TDD (Red-Green-Refactor) methodology. Each task starts with a failing test, implements minimal code to pass, then refactors. Core requirement: **5 seats + 20 parallel booking requests = exactly 5 succeed (zero overselling)**.

## Architecture Decisions

1. **Layered architecture**: Routers → Services → Repositories → Models (no upward dependencies)
2. **Concurrency**: Atomic `UPDATE ... WHERE` for booking (single query, no race conditions)
3. **Auth**: JWT (15min access tokens) + Argon2 password hashing + role-based access (user/admin)
4. **Testing**: Pytest + HTTPX + Testcontainers (real PostgreSQL in Docker)
5. **Database**: PostgreSQL with SQLAlchemy 2.0 async + Alembic migrations
6. **Pricing**: Integer paise (₹1 = 100 paise) to avoid floating-point errors
7. **Soft delete**: Events keep `deleted_at` column; bookings stay valid for audit trail

---

## Phase 1: Foundation & Auth (Tasks 1-11)

### Task 1: Health Check Test Passing

**RED:**
- Test: `test_health_check` (already exists, currently failing)
- Expected failure: No test client setup, app not wired to test fixture
- Files: `backend/app/tests/test_health.py`, `backend/app/tests/conftest.py`
- Commit: `test: add health check test with HTTPX AsyncClient`

**GREEN:**
- Create `conftest.py` with `@pytest.fixture` that returns FastAPI TestClient
- Wire `/health` endpoint to test client
- Test should return 200 with `{"status": "ok"}`
- Files: `backend/app/tests/conftest.py`, `backend/app/main.py`
- Commit: `feat: wire health check endpoint to test client`

**REFACTOR:**
- Extract app factory function if needed
- Clean up fixture imports
- Commit: `refactor: extract app factory for testability`

---

### Task 2: Database Connection & Session Management

**RED:**
- Test: `test_database_connection` (can connect to test DB, run simple query)
- Expected failure: No database engine configured, no session factory
- Files: `backend/app/tests/test_database.py`
- Commit: `test: verify database connection with test query`

**GREEN:**
- Implement `core/database.py`: async engine, session factory, `get_db()` dependency
- Use Testcontainers to spin up PostgreSQL for tests
- Create `conftest.py` fixture that provides test DB session
- Files: `backend/app/core/database.py`, `backend/app/core/config.py`, `backend/app/tests/conftest.py`
- Commit: `feat: add async SQLAlchemy engine and session factory`

**REFACTOR:**
- Separate test config from prod config
- Ensure proper session cleanup (yield pattern)
- Commit: `refactor: separate test and prod database configs`

---

### Task 3: Alembic Setup & Initial Migration

**RED:**
- Test: `test_alembic_migrations_run` (verify migrations can run up and down)
- Expected failure: No Alembic config, no migration files
- Files: `backend/app/tests/test_migrations.py`
- Commit: `test: verify alembic migrations can run`

**GREEN:**
- Initialize Alembic: `alembic init alembic`
- Configure `alembic.ini` and `alembic/env.py` for async
- Create initial migration (empty, just sets up structure)
- Files: `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/001_initial.py`
- Commit: `feat: configure Alembic for async migrations`

**REFACTOR:**
- Extract migration test helper functions
- Document migration workflow in `alembic/README`
- Commit: `refactor: add migration test helpers`

---

### Task 4: User Model & Migration

**RED:**
- Test: `test_user_model_creation` (create user in DB, verify columns)
- Expected failure: No User model, no users table
- Files: `backend/app/tests/test_models.py`
- Commit: `test: verify User model can be created in DB`

**GREEN:**
- Create `models/user.py`: User model with id, name, email, password_hash, role, created_at
- Generate Alembic migration: `alembic revision --autogenerate -m "Create users table"`
- Add constraints: UNIQUE(email), CHECK(role IN ('user', 'admin'))
- Files: `backend/app/models/user.py`, `backend/alembic/versions/002_create_users_table.py`
- Commit: `feat: add User model and migration`

**REFACTOR:**
- Add `__repr__` for debugging
- Extract base model if needed (created_at pattern)
- Commit: `refactor: add User model repr and base model`

---

### Task 5: Event Model & Migration

**RED:**
- Test: `test_event_model_creation` (create event, verify all columns including seats_available)
- Expected failure: No Event model
- Files: `backend/app/tests/test_models.py`
- Commit: `test: verify Event model can be created with constraints`

**GREEN:**
- Create `models/event.py`: Event model with all fields from database-design.md
- Generate migration with constraints: CHECK(ticket_price >= 0), CHECK(seats_available >= 0)
- Add indexes: name (trigram), category, starts_at, ticket_price
- Files: `backend/app/models/event.py`, `backend/alembic/versions/003_create_events_table.py`
- Commit: `feat: add Event model with concurrency-safe constraints`

**REFACTOR:**
- Add event_code generator helper
- Document price in paise convention
- Commit: `refactor: add event_code generator utility`

---

### Task 6: Booking Model & Migration

**RED:**
- Test: `test_booking_model_creation` (create booking with foreign keys to user and event)
- Expected failure: No Booking model
- Files: `backend/app/tests/test_models.py`
- Commit: `test: verify Booking model with foreign key constraints`

**GREEN:**
- Create `models/booking.py`: Booking model with user_id, event_id FKs
- Add constraints: CHECK(tickets > 0), CHECK(status IN ('confirmed', 'cancelled'))
- FK constraints: ON DELETE RESTRICT (preserve audit trail)
- Files: `backend/app/models/booking.py`, `backend/alembic/versions/004_create_bookings_table.py`
- Commit: `feat: add Booking model with audit-safe constraints`

**REFACTOR:**
- Add relationship properties (user, event) for ORM navigation
- Document total_price immutability
- Commit: `refactor: add ORM relationships to Booking model`

---

### Task 7: Argon2 Password Hashing

**RED:**
- Test: `test_password_hashing` (hash password, verify correct/incorrect passwords)
- Expected failure: No password hashing utilities
- Files: `backend/app/tests/test_security.py`
- Commit: `test: verify Argon2 password hashing and verification`

**GREEN:**
- Implement `core/security.py`: `hash_password()` and `verify_password()` using argon2-cffi
- Configure Argon2 params: time_cost=3, memory_cost=65536, parallelism=4
- Files: `backend/app/core/security.py`, `backend/app/core/config.py`
- Commit: `feat: add Argon2 password hashing with secure defaults`

**REFACTOR:**
- Extract password strength validation (optional)
- Add timing-safe comparison
- Commit: `refactor: use timing-safe password verification`

---

### Task 8: User Registration Endpoint

**RED:**
- Test: `test_register_user` (POST /api/auth/register with email, name, password)
- Expected failure: No /auth router, no AuthService
- Files: `backend/app/tests/test_auth.py`
- Commit: `test: verify user registration creates user with hashed password`

**GREEN:**
- Create `schemas/auth.py`: RegisterRequest, RegisterResponse Pydantic models
- Create `repositories/user_repository.py`: create_user(), get_by_email()
- Create `services/auth_service.py`: register() (check duplicate email, hash password)
- Create `routers/auth.py`: POST /api/auth/register
- Mount router in `main.py`
- Files: `backend/app/schemas/auth.py`, `backend/app/repositories/user_repository.py`, 
         `backend/app/services/auth_service.py`, `backend/app/routers/auth.py`, `backend/app/main.py`
- Commit: `feat: implement user registration endpoint`

**REFACTOR:**
- Extract email validation to schema
- Add proper HTTP status codes (201 Created)
- Commit: `refactor: use 201 status for user registration`

---

### Task 9: JWT Token Generation

**RED:**
- Test: `test_create_access_token` (generate JWT, decode, verify claims)
- Expected failure: No JWT utilities
- Files: `backend/app/tests/test_security.py`
- Commit: `test: verify JWT token generation and decoding`

**GREEN:**
- Add to `core/security.py`: `create_access_token()`, `decode_access_token()`
- Include claims: user_id, role, exp (15min)
- Use PyJWT library
- Files: `backend/app/core/security.py`
- Commit: `feat: add JWT token generation and verification`

**REFACTOR:**
- Add token expiry constants to config
- Handle expired token exceptions
- Commit: `refactor: extract JWT config to settings`

---

### Task 10: User Login Endpoint

**RED:**
- Test: `test_login_user` (POST /api/auth/login with email, password, returns JWT)
- Expected failure: No login endpoint
- Files: `backend/app/tests/test_auth.py`
- Commit: `test: verify login returns JWT for valid credentials`

**GREEN:**
- Add `schemas/auth.py`: LoginRequest, LoginResponse (access_token, token_type)
- Add to `services/auth_service.py`: login() (verify password, generate JWT)
- Add to `routers/auth.py`: POST /api/auth/login
- Files: `backend/app/schemas/auth.py`, `backend/app/services/auth_service.py`, `backend/app/routers/auth.py`
- Commit: `feat: implement login endpoint with JWT`

**REFACTOR:**
- Return 401 for invalid credentials (not 404)
- Add rate limiting consideration (document, don't implement yet)
- Commit: `refactor: use proper HTTP status for auth failures`

---

### Task 11: JWT Authentication Dependency

**RED:**
- Test: `test_protected_endpoint_requires_jwt` (call protected route without token → 401)
- Expected failure: No auth dependency
- Files: `backend/app/tests/test_auth.py`
- Commit: `test: verify protected endpoints require valid JWT`

**GREEN:**
- Add to `core/security.py`: `get_current_user()` dependency (extract JWT from header, decode, fetch user)
- Add test endpoint in `routers/auth.py`: GET /api/auth/me (requires auth)
- Files: `backend/app/core/security.py`, `backend/app/routers/auth.py`
- Commit: `feat: add JWT authentication dependency`

**REFACTOR:**
- Handle token expiry, invalid signature gracefully
- Extract bearer token parsing
- Commit: `refactor: improve JWT error handling`

---

### Checkpoint: Foundation Complete
- [ ] All tests pass (pytest backend/app/tests/)
- [ ] Migrations run cleanly (alembic upgrade head)
- [ ] Can register user, login, access protected endpoint
- [ ] Database connection working with Testcontainers

---

## Phase 2: Admin Guard & Event Management (Tasks 12-18)

### Task 12: Admin Role Guard

**RED:**
- Test: `test_admin_only_endpoint` (regular user cannot access admin endpoint → 403)
- Expected failure: No admin guard dependency
- Files: `backend/app/tests/test_auth.py`
- Commit: `test: verify admin guard rejects non-admin users`

**GREEN:**
- Add to `core/security.py`: `require_admin()` dependency (check user.role == 'admin')
- Add test admin-only endpoint
- Files: `backend/app/core/security.py`
- Commit: `feat: add admin role guard dependency`

**REFACTOR:**
- Compose with `get_current_user` dependency
- Add descriptive error messages
- Commit: `refactor: compose admin guard with auth dependency`

---

### Task 13: Create Event Endpoint (Admin Only)

**RED:**
- Test: `test_create_event_as_admin` (POST /api/events with valid event data)
- Expected failure: No events router
- Files: `backend/app/tests/test_events.py`
- Commit: `test: verify admin can create event`

**GREEN:**
- Create `schemas/event.py`: EventCreate, EventResponse (price in paise)
- Create `repositories/event_repository.py`: create_event()
- Create `services/event_service.py`: create_event() (generate event_code)
- Create `routers/events.py`: POST /api/events (requires admin)
- Files: `backend/app/schemas/event.py`, `backend/app/repositories/event_repository.py`,
         `backend/app/services/event_service.py`, `backend/app/routers/events.py`, `backend/app/main.py`
- Commit: `feat: implement create event endpoint for admins`

**REFACTOR:**
- Validate starts_at is in future
- Add event_code uniqueness check
- Commit: `refactor: add event validation rules`

---

### Task 14: Get Event by ID

**RED:**
- Test: `test_get_event_by_id` (GET /api/events/:id returns event details)
- Expected failure: No GET endpoint
- Files: `backend/app/tests/test_events.py`
- Commit: `test: verify get event by id returns details`

**GREEN:**
- Add to `repositories/event_repository.py`: get_by_id()
- Add to `services/event_service.py`: get_event()
- Add to `routers/events.py`: GET /api/events/{event_id}
- Files: `backend/app/repositories/event_repository.py`, `backend/app/services/event_service.py`, `backend/app/routers/events.py`
- Commit: `feat: implement get event by id endpoint`

**REFACTOR:**
- Return 404 if event not found
- Exclude soft-deleted events (WHERE deleted_at IS NULL)
- Commit: `refactor: return 404 for missing events`

---

### Task 15: Update Event (Admin Only)

**RED:**
- Test: `test_update_event_as_admin` (PUT /api/events/:id updates event)
- Expected failure: No PUT endpoint
- Files: `backend/app/tests/test_events.py`
- Commit: `test: verify admin can update event details`

**GREEN:**
- Add `schemas/event.py`: EventUpdate (all fields optional)
- Add to `repositories/event_repository.py`: update_event()
- Add to `services/event_service.py`: update_event()
- Add to `routers/events.py`: PUT /api/events/{event_id} (requires admin)
- Files: `backend/app/schemas/event.py`, `backend/app/repositories/event_repository.py`,
         `backend/app/services/event_service.py`, `backend/app/routers/events.py`
- Commit: `feat: implement update event endpoint for admins`

**REFACTOR:**
- Prevent updating seats_available directly (use add-seats endpoint)
- Validate price changes don't affect existing bookings
- Commit: `refactor: prevent direct seats_available modification`

---

### Task 16: Soft Delete Event (Admin Only)

**RED:**
- Test: `test_delete_event_soft_deletes` (DELETE /api/events/:id sets deleted_at)
- Expected failure: No deleted_at column, no DELETE endpoint
- Files: `backend/app/tests/test_events.py`
- Commit: `test: verify delete event performs soft delete`

**GREEN:**
- Create migration: add `deleted_at TIMESTAMPTZ NULL` to events table
- Add to `repositories/event_repository.py`: soft_delete()
- Add to `services/event_service.py`: delete_event()
- Add to `routers/events.py`: DELETE /api/events/{event_id} (requires admin)
- Files: `backend/alembic/versions/005_add_deleted_at_to_events.py`,
         `backend/app/repositories/event_repository.py`, `backend/app/services/event_service.py`, 
         `backend/app/routers/events.py`
- Commit: `feat: implement soft delete for events`

**REFACTOR:**
- Update all queries to filter WHERE deleted_at IS NULL
- Add restore endpoint (optional)
- Commit: `refactor: filter deleted events in all queries`

---

### Task 17: List All Events

**RED:**
- Test: `test_list_events` (GET /api/events returns paginated list)
- Expected failure: No list endpoint
- Files: `backend/app/tests/test_events.py`
- Commit: `test: verify list events returns paginated results`

**GREEN:**
- Add to `repositories/event_repository.py`: list_events(limit, offset)
- Add to `services/event_service.py`: list_events()
- Add to `routers/events.py`: GET /api/events (no auth required)
- Files: `backend/app/repositories/event_repository.py`, `backend/app/services/event_service.py`, 
         `backend/app/routers/events.py`
- Commit: `feat: implement list events with pagination`

**REFACTOR:**
- Add default limit=20, max limit=100
- Return total count for pagination
- Commit: `refactor: add pagination metadata to list response`

---

### Task 18: Search Events with Filters

**RED:**
- Test: `test_search_events_by_name` (GET /api/events/search?name=concert)
- Test: `test_search_events_by_category` (GET /api/events/search?category=music)
- Test: `test_search_events_by_date_range` (GET /api/events/search?starts_after=2024-12-01)
- Test: `test_search_events_by_price_range` (GET /api/events/search?min_price=0&max_price=50000)
- Expected failure: No search endpoint
- Files: `backend/app/tests/test_events.py`
- Commit: `test: verify event search with multiple filters`

**GREEN:**
- Add `schemas/event.py`: EventSearchParams (name, venue, category, starts_after, starts_before, min_price, max_price)
- Add to `repositories/event_repository.py`: search_events() with dynamic query building
- Add to `services/event_service.py`: search_events()
- Add to `routers/events.py`: GET /api/events/search
- Use ILIKE for name/venue, indexes for category/date/price
- Files: `backend/app/schemas/event.py`, `backend/app/repositories/event_repository.py`,
         `backend/app/services/event_service.py`, `backend/app/routers/events.py`
- Commit: `feat: implement event search with filters`

**REFACTOR:**
- Add query builder helper for cleaner code
- Add fuzzy search using trigram index
- Commit: `refactor: use trigram index for fuzzy name search`

---

### Checkpoint: Event Management Complete
- [ ] Admin can create, update, delete (soft) events
- [ ] Anyone can list and search events
- [ ] All search filters work correctly
- [ ] Soft delete prevents showing deleted events

---

## Phase 3: Booking & Concurrency (Tasks 19-25)

### Task 19: Create Booking (Basic, No Concurrency Yet)

**RED:**
- Test: `test_create_booking` (POST /api/events/:id/book with tickets count)
- Expected failure: No booking endpoint
- Files: `backend/app/tests/test_bookings.py`
- Commit: `test: verify user can book event tickets`

**GREEN:**
- Create `schemas/booking.py`: BookingCreate, BookingResponse
- Create `repositories/booking_repository.py`: create_booking()
- Create `services/booking_service.py`: create_booking() (check availability, decrement seats)
- Create `routers/bookings.py`: POST /api/events/{event_id}/book (requires auth)
- **NOT atomic yet** (naive implementation: SELECT then UPDATE)
- Files: `backend/app/schemas/booking.py`, `backend/app/repositories/booking_repository.py`,
         `backend/app/services/booking_service.py`, `backend/app/routers/bookings.py`, `backend/app/main.py`
- Commit: `feat: implement basic booking creation (non-atomic)`

**REFACTOR:**
- Calculate total_price = tickets × event.ticket_price
- Set status='confirmed', booked_at=NOW()
- Commit: `refactor: add price calculation to booking creation`

---

### Task 20: Booking Validation (Insufficient Seats)

**RED:**
- Test: `test_booking_fails_when_insufficient_seats` (booking 10 tickets for event with 5 seats → 400)
- Expected failure: No validation for seat availability
- Files: `backend/app/tests/test_bookings.py`
- Commit: `test: verify booking fails when seats unavailable`

**GREEN:**
- Add validation in `services/booking_service.py`: check seats_available >= requested_tickets
- Raise HTTPException(400, "Insufficient seats") if not enough
- Files: `backend/app/services/booking_service.py`
- Commit: `feat: add seat availability validation`

**REFACTOR:**
- Return available_seats in error response
- Add custom exception class
- Commit: `refactor: add InsufficientSeatsException with available count`

---

### Task 21: Atomic Booking (Concurrency Fix)

**RED:**
- Test: `test_booking_is_atomic` (5 seats, 10 sequential bookings → first 5 succeed, rest fail)
- Expected failure: Race condition between SELECT and UPDATE
- Files: `backend/app/tests/test_bookings.py`
- Commit: `test: verify atomic booking prevents race conditions`

**GREEN:**
- Replace SELECT then UPDATE with atomic `UPDATE ... WHERE`:
  ```sql
  UPDATE events 
  SET seats_available = seats_available - :tickets 
  WHERE id = :event_id AND seats_available >= :tickets
  RETURNING seats_available
  ```
- Check affected rows: if 0, raise InsufficientSeatsException
- Files: `backend/app/repositories/event_repository.py`, `backend/app/services/booking_service.py`
- Commit: `feat: implement atomic seat decrement with UPDATE WHERE`

**REFACTOR:**
- Add transaction boundaries explicitly
- Document concurrency pattern
- Commit: `refactor: add explicit transaction for booking`

---

### Task 22: Concurrency Test (20 Parallel Requests)

**RED:**
- Test: `test_concurrent_bookings_no_overselling` (5 seats, 20 parallel requests for 1 ticket each → exactly 5 succeed)
- Expected failure: Might pass if Task 21 done correctly, but explicit concurrency test needed
- Files: `backend/app/tests/test_bookings.py`
- Commit: `test: verify 20 parallel bookings succeed exactly 5 times`

**GREEN:**
- Use `asyncio.gather()` to spawn 20 parallel booking requests
- Assert exactly 5 return 200, exactly 15 return 400
- Verify final seats_available = 0
- Files: `backend/app/tests/test_bookings.py`
- Commit: `feat: add concurrency test for zero overselling`

**REFACTOR:**
- Extract concurrency test helper
- Add timing logs for performance analysis
- Commit: `refactor: add concurrency test utilities`

---

### Task 23: Get User's Bookings

**RED:**
- Test: `test_get_my_bookings` (GET /api/bookings/me returns user's bookings)
- Expected failure: No GET endpoint
- Files: `backend/app/tests/test_bookings.py`
- Commit: `test: verify user can list their bookings`

**GREEN:**
- Add to `repositories/booking_repository.py`: get_by_user_id()
- Add to `services/booking_service.py`: get_user_bookings()
- Add to `routers/bookings.py`: GET /api/bookings/me (requires auth)
- Include event details in response (JOIN)
- Files: `backend/app/repositories/booking_repository.py`, `backend/app/services/booking_service.py`,
         `backend/app/routers/bookings.py`
- Commit: `feat: implement get user bookings endpoint`

**REFACTOR:**
- Add pagination
- Filter by status (active/cancelled)
- Commit: `refactor: add pagination to bookings list`

---

### Task 24: Cancel Booking

**RED:**
- Test: `test_cancel_booking` (POST /api/bookings/:id/cancel sets status='cancelled', restores seats)
- Expected failure: No cancel endpoint
- Files: `backend/app/tests/test_bookings.py`
- Commit: `test: verify booking cancellation restores seats`

**GREEN:**
- Add to `repositories/booking_repository.py`: cancel_booking()
- Add to `services/booking_service.py`: cancel_booking() (atomic: UPDATE booking + UPDATE event)
- Add to `routers/bookings.py`: POST /api/bookings/{booking_id}/cancel (requires auth, only own bookings)
- Restore seats: `UPDATE events SET seats_available = seats_available + tickets`
- Files: `backend/app/repositories/booking_repository.py`, `backend/app/services/booking_service.py`,
         `backend/app/routers/bookings.py`
- Commit: `feat: implement booking cancellation with seat restoration`

**REFACTOR:**
- Add transaction boundary for both UPDATEs
- Prevent double cancellation (check status='confirmed')
- Commit: `refactor: add idempotency check for cancellation`

---

### Task 25: Add Seats to Existing Booking

**RED:**
- Test: `test_add_seats_to_booking` (POST /api/bookings/:id/add-seats increases ticket count)
- Expected failure: No add-seats endpoint
- Files: `backend/app/tests/test_bookings.py`
- Commit: `test: verify adding seats to booking updates count and price`

**GREEN:**
- Add `schemas/booking.py`: AddSeatsRequest (additional_tickets)
- Add to `services/booking_service.py`: add_seats() (atomic UPDATE event + UPDATE booking)
- Add to `routers/bookings.py`: POST /api/bookings/{booking_id}/add-seats (requires auth)
- Update total_price += additional_tickets × event.ticket_price
- Files: `backend/app/schemas/booking.py`, `backend/app/services/booking_service.py`,
         `backend/app/routers/bookings.py`
- Commit: `feat: implement add seats to booking`

**REFACTOR:**
- Reuse atomic seat decrement pattern from Task 21
- Prevent adding seats to cancelled bookings
- Commit: `refactor: reuse atomic decrement for add-seats`

---

### Checkpoint: Booking Complete
- [ ] Users can book tickets (atomic, no race conditions)
- [ ] 20 parallel requests → exactly 5 succeed (zero overselling)
- [ ] Users can view their bookings
- [ ] Users can cancel bookings (seats restored)
- [ ] Users can add seats to existing bookings

---

## Phase 4: Edge Cases & Integration (Tasks 26-28)

### Task 26: Booking Already-Deleted Event

**RED:**
- Test: `test_cannot_book_deleted_event` (book soft-deleted event → 404)
- Expected failure: No check for deleted_at
- Files: `backend/app/tests/test_bookings.py`
- Commit: `test: verify booking deleted event returns 404`

**GREEN:**
- Update `repositories/event_repository.py`: get_by_id() filters WHERE deleted_at IS NULL
- Booking service automatically returns 404 if event not found
- Files: `backend/app/repositories/event_repository.py`
- Commit: `feat: prevent booking deleted events`

**REFACTOR:**
- Add explicit error message: "Event not found or no longer available"
- Commit: `refactor: improve deleted event error message`

---

### Task 27: Cannot Cancel Another User's Booking

**RED:**
- Test: `test_cannot_cancel_other_user_booking` (user A cannot cancel user B's booking → 403)
- Expected failure: No ownership check
- Files: `backend/app/tests/test_bookings.py`
- Commit: `test: verify users cannot cancel others' bookings`

**GREEN:**
- Add ownership check in `services/booking_service.py`: verify booking.user_id == current_user.id
- Raise HTTPException(403, "Not authorized")
- Files: `backend/app/services/booking_service.py`
- Commit: `feat: add booking ownership validation`

**REFACTOR:**
- Extract ownership check to helper function
- Admins can cancel any booking (optional)
- Commit: `refactor: extract booking ownership check`

---

### Task 28: Integration Test (Full Booking Flow)

**RED:**
- Test: `test_full_booking_flow` (register → login → list events → book → view bookings → cancel)
- Expected failure: May pass if all previous tasks done, but explicit end-to-end test needed
- Files: `backend/app/tests/test_integration.py`
- Commit: `test: verify complete user booking flow end-to-end`

**GREEN:**
- Create end-to-end test hitting all endpoints in sequence
- Assert state at each step
- Files: `backend/app/tests/test_integration.py`
- Commit: `feat: add end-to-end integration test`

**REFACTOR:**
- Extract test scenario helpers
- Add performance benchmarks
- Commit: `refactor: add integration test utilities`

---

### Final Checkpoint: MVP Complete
- [ ] All 28 tasks complete
- [ ] All tests pass (100+ tests)
- [ ] Concurrency test passes (20 requests → 5 succeed)
- [ ] Integration test passes (full flow)
- [ ] Zero overselling guarantee verified
- [ ] Database migrations clean
- [ ] Code coverage > 90% (optional)
- [ ] Ready for frontend integration

---

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| **Testcontainers slow** | Long test runtime | Use test database caching, run tests in parallel |
| **Race condition in tests** | Flaky concurrency tests | Use deterministic test data, explicit transaction control |
| **Migration conflicts** | Failed deployments | Always test migrations on fresh DB, write reversible migrations |
| **JWT token expiry during tests** | Auth tests fail intermittently | Use test tokens with long expiry or mock time |
| **Concurrent UPDATE deadlock** | Bookings fail under load | Use `SKIP LOCKED` or timeout with retry (Phase 2 only) |

---

## Out of Scope (Future Phases)

Explicitly excluded from this plan (mentioned in architecture but not implemented):

- ❌ `tickets` table with QR codes (Phase 5)
- ❌ `/api/tickets/{id}/verify` endpoint
- ❌ `idempotency_keys` table (Phase 3)
- ❌ `outbox_events` table (Phase 4)
- ❌ Redis caching
- ❌ Celery background workers
- ❌ Email notifications
- ❌ Refresh tokens (only access tokens)
- ❌ Rate limiting
- ❌ Audit logging beyond created_at/cancelled_at
- ❌ Frontend implementation

---

## Task Count Summary

- **Phase 1 (Foundation & Auth):** 11 tasks
- **Phase 2 (Admin & Events):** 7 tasks
- **Phase 3 (Booking & Concurrency):** 7 tasks
- **Phase 4 (Edge Cases & Integration):** 3 tasks
- **Total:** 28 tasks

Each task follows **Red → Green → Refactor** strictly. No skipping tests. No implementing features without failing tests first.

---

## Verification Before Starting

- [ ] Testcontainers can spin up PostgreSQL
- [ ] pytest + pytest-asyncio installed
- [ ] HTTPX AsyncClient working
- [ ] Alembic configured
- [ ] Environment variables in .env.example match config.py
- [ ] Docker Compose with PostgreSQL running

## See Also

- docs/architecture.md (layered architecture, concurrency strategy)
- docs/database-design.md (schema, constraints, indexes)
- backend/app/tests/conftest.py (test fixtures)
