# EventFlow

EventFlow is a full-stack event ticket booking system with a hard
guarantee: **zero overselling**. If an event has 5 seats left and 20
people try to book at the same moment, exactly 5 bookings succeed and
15 are rejected — enforced atomically by the database, not by
application-level checks.

Customers can discover and book events, manage their bookings, and
cancel before an event starts. Administrators manage the event
catalogue and see every booking in the system.

## 🌐 Live Deployment

- **Frontend (Vercel):** https://frontend-olive-mu-48.vercel.app/
- **Backend API (Render):** https://eventflow-backend-d6o3.onrender.com
  ([health check](https://eventflow-backend-d6o3.onrender.com/health) ·
  [Swagger docs](https://eventflow-backend-d6o3.onrender.com/docs))
- **Database (Render PostgreSQL 18, Oregon):**
  `postgresql+asyncpg://eventflow_e17v_user:••••@dpg-dcf1mtd6e07s73b8n6dg-a.oregon-postgres.render.com:5432/eventflow_e17v`
  - Password omitted here for security (public repo) — the full
    `DATABASE_URL` (with password) is set in the Render service's
    environment variables.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Tech Stack](#2-tech-stack)
3. [System Architecture](#3-system-architecture)
4. [Features](#4-features)
5. [Setup Instructions](#5-setup-instructions)
6. [API Documentation](#6-api-documentation)
7. [Screenshots](#7-screenshots)
8. [Test Report](#8-test-report)
9. [My AI Usage](#9-my-ai-usage)
10. [Documentation References](#10-documentation-references)

---

## 1. Project Overview

EventFlow was built as a test-driven kata covering REST API design,
relational database modelling, concurrency control, authentication,
automated testing against a real database, and a complete React
frontend wired to the API.

The interesting problem is not CRUD — it is **concurrent seat
reservation**. A naïve "read seats, check, decrement" flow oversells
under parallel load. EventFlow solves this with a single conditional
`UPDATE ... WHERE seats_available >= :tickets ... RETURNING *`, so
PostgreSQL's row locking serialises competing bookings and the
`CHECK (seats_available >= 0)` constraint makes negative inventory
impossible even if application code misbehaves.

Other deliberate design decisions:

- **Price immutability** — every booking stores `total_price` =
  `tickets × ticket_price` at booking time, in integer paise
  (₹1 = 100 paise) to avoid floating-point errors. Later price edits
  never rewrite history.
- **Soft delete** — deleting an event sets `deleted_at`; bookings and
  the audit trail survive, listings hide the event.
- **Atomic cancellation** — a booking flips to `cancelled` only via
  `UPDATE ... WHERE status = 'confirmed'`, so double-cancel cannot
  restore seats twice; seat restoration happens in the same
  transaction.
- **Layered backend** — Routers → Services → Repositories → Models,
  with transaction boundaries in the service layer.

## 2. Tech Stack

| Layer | Technology |
|---|---|
| Backend API | Python 3.11+, FastAPI, Pydantic v2 |
| Database | PostgreSQL 16 (Docker Compose), SQLAlchemy 2.0 async, Alembic |
| Auth | JWT bearer tokens (access token, 15 min), Argon2id password hashing, role-based access (`user` / `admin`) |
| Frontend | React 18, Vite 6, Tailwind CSS v4, React Router 6 |
| Testing | Pytest, pytest-asyncio, HTTPX, Testcontainers (real PostgreSQL) |
| Lint / types | Ruff (pinned in `backend/requirements.txt` and CI), mypy (CI) |
| CI/CD | GitHub Actions (`.github/workflows/ci.yml`): lint → test → Docker build |
| Local infra | Docker Compose (PostgreSQL only) |

## 3. System Architecture

```mermaid
flowchart LR
    Browser["Browser SPA<br/>React + Vite + Tailwind"]
    Proxy["Vite dev proxy<br/>/api → localhost:8000"]
    API["FastAPI Routers<br/>auth · events · bookings"]
    Svc["Services<br/>business rules + transactions"]
    Repo["Repositories<br/>SQLAlchemy queries"]
    DB[("PostgreSQL 16<br/>users · events · bookings")]

    Browser --> Proxy --> API --> Svc --> Repo --> DB
```

Full system architecture (rendered from
[docs/architecture.md](docs/architecture.md)):

![EventFlow system architecture](architect.png)

### Database schema (ER diagram)

Source: [docs/database-design.md](docs/database-design.md) — diagram
below matches the implemented schema, including the later
`description`, `image_url` and `deleted_at` columns on `events`.

```mermaid
erDiagram
    users ||--o{ bookings : creates
    events ||--o{ bookings : contains

    users {
        bigserial id PK
        varchar(100) name
        varchar(255) email UK
        varchar(255) password_hash
        varchar(10) role
        timestamptz created_at
    }

    events {
        bigserial id PK
        varchar(50) event_code UK
        varchar(200) name
        varchar(200) venue
        varchar(50) category
        text description
        varchar(500) image_url
        timestamptz starts_at
        integer ticket_price
        integer seats_available
        timestamptz created_at
        timestamptz deleted_at
    }

    bookings {
        bigserial id PK
        bigint user_id FK
        bigint event_id FK
        integer tickets
        integer total_price
        varchar(20) status
        timestamptz booked_at
        timestamptz cancelled_at
    }
```

Request flow for a booking:

1. `POST /api/events/:id/book` reaches `EventService.book_event`.
2. Early, friendly validations run (event exists and is not deleted,
   event has not started) — these are for clear error messages only;
   correctness never depends on them.
3. `EventRepository.decrement_seats_atomic` issues one statement:
   `UPDATE events SET seats_available = seats_available - :n WHERE id = :id
   AND deleted_at IS NULL AND seats_available >= :n AND starts_at > NOW()
   RETURNING *`. PostgreSQL locks the row, re-evaluates the `WHERE`
   clause against the newest row version, and returns nothing when
   seats are insufficient or the event has started/been deleted.
4. On success the booking row is inserted and the transaction commits
   (all-or-nothing). On zero rows returned the API responds
   `409 INSUFFICIENT_SEATS`.

Frontend state: `AuthContext` holds the JWT + current user (validated
via `GET /api/auth/me`), a toast context surfaces API errors, event
filters live in the URL query string, and all HTTP goes through one
centralised API service (`frontend/src/lib/api.js`) that maps backend
error codes to user-facing messages. In production the same relative
`/api` calls work behind any reverse proxy; CORS origins are
configurable via `CORS_ORIGINS`.

See [docs/architecture.md](docs/architecture.md) for the full design
rationale (including the alternatives considered for concurrency) and
[docs/database-design.md](docs/database-design.md) for the schema.

## 4. Features

**Customers**

- Register / log in (JWT), password policy enforced server-side
- Landing page with hero search, category browsing, trending and
  upcoming events
- Event discovery with search by name/venue, category filter, date
  range, price range (₹), and sorting — backed by
  `GET /api/events/search`
- Event details with ticket quantity selector capped at available
  seats, dynamic total, booking confirmation modal
- My Bookings: All / Confirmed / Cancelled tabs, cancel eligible
  bookings (own, confirmed, event not started) with confirmation;
  seats are restored atomically
- Clear states everywhere: loading skeletons, empty results, errors
  with retry, sold-out and already-started events, expired-session
  handling (401 → back to login)

**Administrators**

- Dashboard overview: totals, upcoming events, available seats,
  recent bookings, category/seat analytics
- Event management: create (with duplicate-event-code detection),
  edit, soft-delete, and add-seats — all proving the atomic patterns
- Booking management: every booking with owner email, event, tickets,
  total, date and status; search, status filter, pagination
  (`GET /api/bookings`)

**Platform**

- Atomic zero-oversell booking, cancellation and add-seats
- Consistent error envelope `{ "error": { "code", "message", "details?" } }`
- Optional demo seed (`backend/scripts/seed_demo.py`): admin + two
  users, 8 events across all categories (incl. low-seat and sold-out
  states), sample bookings
- Optional event `description` and `image_url`; when absent the UI
  falls back to category imagery/blurbs

Not implemented (designed, see docs): QR ticket verification,
idempotency keys, transactional outbox/email, refresh tokens,
rate limiting, specific-seat selection.

## 5. Setup Instructions

### Prerequisites

- Python 3.11+
- Node.js 18+ and npm
- Docker (for PostgreSQL and the Testcontainers-based tests)

### Backend

```bash
cd backend
cp ../.env.example .env          # adjust DATABASE_URL if needed (see note below)
pip install -r requirements.txt

# Database (from the repository root)
docker compose up -d postgres    # publishes host port 5433 -> container 5432

# Optional: demo data (admin + demo users, sample events/bookings)
python scripts/seed_demo.py

# API server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Verify: `curl http://127.0.0.1:8000/health` → `{"status":"ok"}`.
Interactive API docs are available at `http://127.0.0.1:8000/docs`.

> **Port note:** `docker-compose.yml` publishes PostgreSQL on host
> port **5433** (container 5432) and the default `DATABASE_URL` in
> `backend/app/core/config.py` / `.env.example` matches
> (`127.0.0.1:5433`). If you change one, change the other (and your
> `.env`) together — e.g. to `5432` on a machine with no local
> PostgreSQLbound to that port.

### Frontend

```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173 — proxies /api to the backend on :8000
```

Production build: `npm run build` (output in `frontend/dist/`),
preview with `npm run preview`.

### Demo accounts (after seeding)

| Role | Email | Password |
|---|---|---|
| Admin | `admin@eventflow.app` | `Admin@1234` |
| User | `demo@eventflow.app` | `User@1234` |
| User | `sam@eventflow.app` | `User@1234` |

## 6. API Documentation

Base URL: `http://localhost:8000`. Authenticated endpoints need
`Authorization: Bearer <access_token>`. Prices are integer **paise**
(₹1 = 100). All errors use one envelope:

```json
{ "error": { "code": "INSUFFICIENT_SEATS", "message": "Not enough seats available..." } }
```

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/register` | — | Register (`{name, email, password}` → 201 user; 409 duplicate email) |
| POST | `/api/auth/login` | — | Log in (`{email, password}` → `{access_token, token_type}`; 401 invalid credentials) |
| GET | `/api/auth/me` | User | Current user profile |
| GET | `/api/events` | — | Upcoming events (`?limit=50&offset=0`, max limit 100) |
| GET | `/api/events/search` | — | Search: `q`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price` (paise), `limit`, `offset` |
| GET | `/api/events/{id}` | — | Single event (404 if missing/deleted) |
| POST | `/api/events` | Admin | Create event (409 duplicate `event_code`) |
| PUT | `/api/events/{id}` | Admin | Replace event fields |
| DELETE | `/api/events/{id}` | Admin | Soft-delete event (204) |
| POST | `/api/events/{id}/book` | User | Book `{tickets}` → 201 booking; 409 insufficient seats; 400 already started |
| POST | `/api/events/{id}/add-seats` | Admin | Add `{seats}` to availability |
| GET | `/api/bookings/me` | User | My bookings, newest first |
| POST | `/api/bookings/{id}/cancel` | Owner | Cancel (403 not owner, 400 started, 409 already cancelled); seats restored |
| GET | `/api/bookings` | Admin | All bookings with `user_email`/`event_name`; `?search=&status=&limit=&offset=` → `{items, total, limit, offset}` |
| GET | `/health` | — | Liveness probe |

Examples:

```bash
# Register + log in
curl -X POST localhost:8000/api/auth/register -H 'Content-Type: application/json' \
  -d '{"name":"Aarav Sharma","email":"aarav@example.com","password":"User@1234"}'
TOKEN=$(curl -s -X POST localhost:8000/api/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"aarav@example.com","password":"User@1234"}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# Book 2 tickets (409 if fewer than 2 seats remain)
curl -X POST localhost:8000/api/events/1/book -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"tickets": 2}'

# Search upcoming concerts under ₹1,000
curl "localhost:8000/api/events/search?category=Concerts&max_price=100000"
```

## 7. Screenshots

Landing page — hero with typewriter headline (“Create Stories.” mid-cycle)
and search:

![EventFlow landing page hero](docs/screenshots/landing.png)

Magnetic carousel expanded (Conferences poster open, others blurred):

![Magnetic carousel expanded](docs/screenshots/landing-carousel.png)

Browse-by-category section:

![Browse by category](docs/screenshots/landing-categories.png)

Demo Videos - 
[Video1](https://drive.google.com/file/d/1u7aBjQUQ-W9ZmjsbzszcMVbkbMqBjcTN/view?usp=drive_link)
[Video2](https://drive.google.com/file/d/1Ue732x9v81k2RDxggkzq3gxPkexRMawJ/view?usp=drive_link)

| Screen | Path | Status |
|---|---|---|
| Landing page (hero, search, carousel) | `docs/screenshots/landing.png` | Added |
| Magnetic carousel expanded | `docs/screenshots/landing-carousel.png` | Added |
| Categories section | `docs/screenshots/landing-categories.png` | Added |


## 8. Test Report

Last recorded runs: **12 Dec 2026** (local machine). No coverage run
has been recorded yet.

| Suite | Command | Result |
|---|---|---|
| API/unit suite (SQLite harness, concurrency file excluded) | `pytest app/tests/ --ignore=app/tests/test_booking_concurrency.py` | **86 passed, 1 failed** (6 warnings) |
| PostgreSQL concurrency integration (Testcontainers) | `pytest app/tests/test_booking_concurrency.py` | **2 passed** |
| **Total** | | **88 passed, 1 failed (89 tests)** |

The single failure is
`test_book_concurrent_requests_no_oversell` in
`app/tests/test_bookings.py`: the SQLite test harness shares one
session across concurrent requests (`Session is already flushing`),
so it cannot exercise real row-lock contention. The equivalent
guarantee is verified against real PostgreSQL by
`test_booking_concurrency.py` (below). This limitation is also
documented in `backend/docs/IMPLEMENTATION_SUMMARY.md` and
`REVIEW_RESPONSE.md`.

**Test coverage:** Not recorded yet.

Important business rules covered by tests:

- **Zero overselling:** 20 parallel 1-ticket requests against 5 seats
  → exactly 5×201, 15×409, `seats_available = 0`, 5 booking rows
  (×10 runs); and 4 parallel 3-ticket requests against 10 seats →
  exactly 3 succeed, 1 rejected, 1 seat left (×10 runs)
- Ticket count must be a whole number ≥ 1 and ≤ seats available;
  invalid requests (422 / 409) leave seats unchanged
- Bookings for past/started events are rejected (400), including the
  atomic DB-level `starts_at > NOW()` check that closes the
  check-then-act race with admin edits
- Duplicate `event_code` rejected on create and update (409);
  duplicate email rejected on register (409)
- Auth: registration validation incl. password policy, login,
  JWT-protected endpoints (401), admin-only endpoints (403)
- Cancellation: owner-only (403), already-cancelled is rejected
  (409) and cannot restore seats twice, seats are restored on
  success, already-started events cannot be cancelled
- Add-seats is atomic and cannot lose updates against concurrent
  bookings
- Price snapshot: `total_price` equals tickets × price at booking
  time (paise)
- Search filters (name, venue, category, date/price ranges),
  combined filters, `min_price > max_price` → 422, no-match → `[]`
- Soft delete: deleted events disappear from list/search/get and
  cannot be booked, bookings remain intact

Lint: `ruff check .` (backend) passes with ruff 0.17.7 — see
`backend/pyproject.toml` for the one documented exception (B008,
FastAPI's `Depends()`-in-defaults idiom).

## 9. My AI Usage

**Tools used:** Kiro and OpenCode (with the Muse Ember model) as the primary
AI coding assistant throughout this project, plus Originkit
component snippets (`Magnetic Carousel`, `Typewriter`) that I
provided as reference code and had ported/adapted.

**How it helped:**

- *Design & planning* — stress-testing the architecture before
  coding: comparing concurrency strategies (`SELECT … FOR UPDATE`
  vs optimistic locking vs atomic `UPDATE … WHERE`), drafting the
  layered Router → Service → Repository structure, and reviewing the
  schema in [docs/database-design.md](docs/database-design.md).
- *Test-first workflow* — generating pytest cases for auth, events,
  bookings and search, then debugging them through several rounds:
  including root-causing a Testcontainers hang (an upstream
  Windows/npipe hostname-parsing bug), a cross-event-loop pooled
  connection failure, and a test-fixture commit bug that made
  HTTP-created events invisible to later requests. Each fix was
  verified by re-running the failing tests.
- *Implementation* — boilerplate for routers/services/repositories,
  Pydantic schemas, the atomic seat/cancel SQL, the admin bookings
  endpoint, CORS wiring, and seed data.
- *Frontend* — the complete React SPA: design system, all customer
  and admin screens, the centralised API layer with per-status error
  mapping, and adapting the Originkit carousel/typewriter snippets
  into accessible, responsive components (keyboard support,
  reduced-motion handling, no new runtime dependencies).
- *Review & documentation* — a critical review pass that found and
  fixed a transaction-boundary layering violation, a past-event
  booking race condition, and a missing `GET /api/events/{id}`
  endpoint (documented in `REVIEW_RESPONSE.md`); plus this README
  and the lint cleanup (ruff autofix + manual fixes).

**Reflection:** AI assistance dramatically sped up boilerplate,
test drafting and debugging — several subtle bugs (a route-ordering
422 on `/search`, silently rolled-back test fixtures, an upstream
library parsing bug) were found precisely because tests were run
against real PostgreSQL instead of trusting generated code. It also
made mistakes that a human had to catch: over-eager design patterns,
a first frontend pass that looked generic, and fixes that needed
rework once actually executed. My workflow became: let the AI draft
fast, then verify everything with the test suite, inspect diffs
critically, and make the final design/trade-off calls myself.
I would not submit generated code I could not explain in an
interview — every AI-produced section here was read, tested, and
adjusted by me.

## 10. Documentation References

Design and implementation documents kept in this repository:

- [docs/architecture.md](docs/architecture.md) — system architecture,
  layered backend design, concurrency strategy comparison, stack
  decisions, risks/open questions
- [docs/database-design.md](docs/database-design.md) — ERD, table
  schemas, constraints, indexes, paise pricing, soft-delete and
  seat-restoration design (some sections describe planned Phase-4
  tables — tickets/idempotency/outbox — that are not implemented)
- [docs/plan.md](docs/plan.md) — TDD implementation plan
  (Red-Green-Refactor task breakdown)
- [backend/docs/api_design.md](backend/docs/api_design.md) — API
  design principles: resource design, pagination, status codes,
  error format, security notes
- [backend/docs/IMPLEMENTATION_SUMMARY.md](backend/docs/IMPLEMENTATION_SUMMARY.md)
  — earlier TDD implementation summary and test breakdown
  (59/60 at that time; superseded by §8 above)
- [backend/docs/FIXES_APPLIED.md](backend/docs/FIXES_APPLIED.md) —
  review fixes (transaction boundaries, past-event race,
  `GET /api/events/{id}`)
- [backend/docs/indexes.md](backend/docs/indexes.md) and
  [backend/docs/migration_notes.md](backend/docs/migration_notes.md)
  — index rationale and migration guidance
- [REVIEW_RESPONSE.md](REVIEW_RESPONSE.md) — code-review response
  for the three critical fixes
- [frontend/README.md](frontend/README.md) — frontend setup, design
  system and structure

Where a design document and the code disagree (e.g. planned-but-not-
built features), the implemented behaviour described in §4 and §6 of
this README is authoritative.
