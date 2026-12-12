# EventFlow Database Design

## 1. Entity Relationship Diagram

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
        timestamptz starts_at
        integer ticket_price
        integer seats_available
        timestamptz created_at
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

---

## 2. Table Schemas with Column Details

### 2.1 `users` Table

| Column | Type | Nullable | Default | Why |
|--------|------|----------|---------|-----|
| `id` | `BIGSERIAL` | NOT NULL | auto-increment | Primary key; BIGSERIAL handles 9.2 quintillion users, future-proof for large scale |
| `name` | `VARCHAR(100)` | NOT NULL | - | Display name; limit prevents abuse; NOT NULL ensures we always have something to show |
| `email` | `VARCHAR(255)` | NOT NULL | - | Login identifier; 255 is RFC 5321 max; unique constraint enforced separately |
| `password_hash` | `VARCHAR(255)` | NOT NULL | - | Argon2 hash output; 255 handles hash + salt + params; never store plaintext |
| `role` | `VARCHAR(10)` | NOT NULL | `'user'` | RBAC: `'user'` or `'admin'`; CHECK constraint enforces enum; default new signups are regular users |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Audit trail; TIMESTAMPTZ stores UTC + timezone for global events; useful for analytics |

**Constraints:**
- `PRIMARY KEY (id)`
- `UNIQUE (email)` — prevents duplicate accounts
- `CHECK (role IN ('user', 'admin'))` — enforces valid roles at DB level
- `CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$')` — basic email format validation

**Indexes:**
- `CREATE UNIQUE INDEX idx_users_email_lower ON users (LOWER(email));` — case-insensitive email lookup for login

---

### 2.2 `events` Table

| Column | Type | Nullable | Default | Why |
|--------|------|----------|---------|-----|
| `id` | `BIGSERIAL` | NOT NULL | auto-increment | Primary key; BIGSERIAL handles massive event catalog growth |
| `event_code` | `VARCHAR(50)` | NOT NULL | - | Human-readable unique identifier (e.g., `CONCERT-2024-12-25-NYC`); for URLs, QR codes, support tickets; unique constraint enforced |
| `name` | `VARCHAR(200)` | NOT NULL | - | Event title for display; 200 chars allows descriptive names without abuse |
| `venue` | `VARCHAR(200)` | NOT NULL | - | Physical location; searchable field; 200 chars handles full addresses |
| `category` | `VARCHAR(50)` | NOT NULL | - | Type of event (`concert`, `sports`, `conference`); indexed for filtering; no enum to allow easy category additions |
| `starts_at` | `TIMESTAMPTZ` | NOT NULL | - | Event start time; TIMESTAMPTZ handles timezone conversions; indexed for date range searches |
| `ticket_price` | `INTEGER` | NOT NULL | - | Price in **paise** (₹1 = 100 paise); integer avoids floating-point rounding errors; CHECK ensures non-negative |
| `seats_available` | `INTEGER` | NOT NULL | - | Current available capacity; decremented atomically during booking; CHECK prevents negative overselling |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Audit trail; when event was created |

**Constraints:**
- `PRIMARY KEY (id)`
- `UNIQUE (event_code)` — prevents duplicate event codes
- `CHECK (ticket_price >= 0)` — no negative prices (free events are `0`)
- `CHECK (seats_available >= 0)` — prevents overselling at DB level
- `CHECK (starts_at > created_at)` — sanity check: event must start after creation

**Indexes:**
```sql
-- Search by name (case-insensitive partial match)
CREATE INDEX idx_events_name_trgm ON events USING gin (name gin_trgm_ops);

-- Filter by venue (exact/prefix match)
CREATE INDEX idx_events_venue ON events (venue);

-- Filter by category (exact match)
CREATE INDEX idx_events_category ON events (category);

-- Date range queries (upcoming events, past events)
CREATE INDEX idx_events_starts_at ON events (starts_at);

-- Price range filter (e.g., events under ₹500)
CREATE INDEX idx_events_ticket_price ON events (ticket_price);

-- Composite index for common query: category + date range
CREATE INDEX idx_events_category_starts_at ON events (category, starts_at);

-- Find available events (seats > 0)
CREATE INDEX idx_events_seats_available ON events (seats_available) WHERE seats_available > 0;
```

**Index Rationale:**
| Index | Serves Query | Why |
|-------|-------------|-----|
| `idx_events_name_trgm` | `WHERE name ILIKE '%concert%'` | Trigram GIN index for fuzzy text search; handles typos |
| `idx_events_venue` | `WHERE venue = 'Madison Square Garden'` | Exact venue lookup for search filters |
| `idx_events_category` | `WHERE category = 'sports'` | Category dropdown filter |
| `idx_events_starts_at` | `WHERE starts_at BETWEEN '2024-12-01' AND '2024-12-31'` | Date range picker in search |
| `idx_events_ticket_price` | `WHERE ticket_price BETWEEN 0 AND 50000` | Price slider filter (₹0-₹500) |
| `idx_events_category_starts_at` | `WHERE category = 'concert' AND starts_at > NOW()` | "Upcoming concerts" query (most common) |
| `idx_events_seats_available` | `WHERE seats_available > 0` | Partial index only on bookable events; smaller, faster |

---

### 2.3 `bookings` Table

| Column | Type | Nullable | Default | Why |
|--------|------|----------|---------|-----|
| `id` | `BIGSERIAL` | NOT NULL | auto-increment | Primary key; unique booking reference number |
| `user_id` | `BIGINT` | NOT NULL | - | Foreign key to `users`; who made the booking; indexed for "my bookings" queries |
| `event_id` | `BIGINT` | NOT NULL | - | Foreign key to `events`; which event was booked; indexed for "event attendees" queries |
| `tickets` | `INTEGER` | NOT NULL | - | Number of seats booked in this transaction; CHECK ensures positive; needed to restore `seats_available` on cancellation |
| `total_price` | `INTEGER` | NOT NULL | - | Price **at booking time** in paise; immutable; prevents price change disputes; computed as `tickets × event.ticket_price` during booking |
| `status` | `VARCHAR(20)` | NOT NULL | `'confirmed'` | Booking state: `'confirmed'` or `'cancelled'`; CHECK constraint enforces enum; default is confirmed |
| `booked_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | When booking was created; immutable; audit trail |
| `cancelled_at` | `TIMESTAMPTZ` | NULL | `NULL` | When booking was cancelled; NULL if active; set on cancellation; enables cancellation time-based refund logic |

**Constraints:**
- `PRIMARY KEY (id)`
- `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT` — cannot delete user with active bookings
- `FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE RESTRICT` — cannot delete event with existing bookings
- `CHECK (tickets > 0)` — must book at least 1 ticket
- `CHECK (total_price >= 0)` — price cannot be negative (free events are `0`)
- `CHECK (status IN ('confirmed', 'cancelled'))` — enforces valid statuses
- `CHECK ((status = 'cancelled' AND cancelled_at IS NOT NULL) OR (status = 'confirmed' AND cancelled_at IS NULL))` — cancelled bookings must have cancelled_at timestamp

**Indexes:**
```sql
-- User's booking history (most common query)
CREATE INDEX idx_bookings_user_id ON bookings (user_id);

-- Event's bookings (for analytics, attendee lists)
CREATE INDEX idx_bookings_event_id ON bookings (event_id);

-- Active bookings for an event (revenue calculation)
CREATE INDEX idx_bookings_event_status ON bookings (event_id, status) WHERE status = 'confirmed';

-- User's active bookings (dashboard)
CREATE INDEX idx_bookings_user_status ON bookings (user_id, status) WHERE status = 'confirmed';
```

---

## 3. Database-Level Constraints

### 3.1 Foreign Key Constraints

| Foreign Key | Relationship | ON DELETE Behavior | Why |
|-------------|--------------|-------------------|-----|
| `bookings.user_id → users.id` | Many-to-One | `RESTRICT` | Cannot delete a user who has bookings (active or cancelled); preserves financial/legal audit trail; require explicit cancellation + anonymization process |
| `bookings.event_id → events.id` | Many-to-One | `RESTRICT` | Cannot delete an event with existing bookings; prevents orphaned bookings and revenue loss; use soft delete pattern instead (see Section 4.4) |

**Why `RESTRICT` over `CASCADE`?**
- `CASCADE` would silently delete bookings when user/event is deleted → data loss, broken audit trail
- `RESTRICT` forces explicit handling: cancel all bookings first, then delete
- Financial records must be immutable for accounting/tax purposes

**Why not `SET NULL`?**
- Booking without a user/event is meaningless
- Breaks referential integrity

---

### 3.2 Unique Constraints

| Table | Columns | Why |
|-------|---------|-----|
| `users` | `(email)` | One account per email; prevents duplicate registrations; login identifier |
| `events` | `(event_code)` | Human-readable unique URLs (`/events/CONCERT-2024-12-25-NYC`); QR code embedding |

---

### 3.3 CHECK Constraints Summary

| Table | Constraint | Why |
|-------|-----------|-----|
| `users` | `role IN ('user', 'admin')` | Type safety; prevents invalid roles like `'superuser'` or typos |
| `events` | `ticket_price >= 0` | No negative prices; free events use `0` |
| `events` | `seats_available >= 0` | Prevents overselling at DB level; failsafe for race conditions |
| `events` | `starts_at > created_at` | Sanity check; event cannot start before it's created |
| `bookings` | `tickets > 0` | Must book at least one ticket |
| `bookings` | `total_price >= 0` | No negative revenue |
| `bookings` | `status IN ('confirmed', 'cancelled')` | Enum enforcement; prevents invalid states |
| `bookings` | `cancelled_at` consistency | If cancelled, must have timestamp; if confirmed, must be NULL |

---

## 4. Design Decisions

### 4.1 Why Price in Paise (Integer)?

**Decision:** Store `ticket_price` and `total_price` as `INTEGER` in paise (1 rupee = 100 paise).

**Rationale:**
| Issue with DECIMAL/FLOAT | Solution with INTEGER |
|-------------------------|----------------------|
| Floating-point rounding errors (`0.1 + 0.2 ≠ 0.3`) | Exact arithmetic; no rounding |
| `DECIMAL(10,2)` requires more storage (5-9 bytes) | `INTEGER` uses 4 bytes; faster comparisons |
| Currency arithmetic prone to precision loss | Multiply by 100 upfront; display layer divides |
| Tax calculations compound errors | Integer math is deterministic |

**Example:**
```
Ticket: ₹299.99 → store as 29999 paise
3 tickets → 3 × 29999 = 89997 paise = ₹899.97
Display: 89997 / 100 = ₹899.97
```

**Supported Range:**
- PostgreSQL `INTEGER`: -2.1B to +2.1B
- Max price: 2,147,483,647 paise = ₹21,474,836.47 (21 crore rupees)
- Sufficient for event tickets; use `BIGINT` if needed

---

### 4.2 Why Store `total_price` in Bookings?

**Decision:** Denormalize price by storing `total_price` in `bookings` instead of computing it from `events.ticket_price`.

**Rationale:**
| Without `total_price` | With `total_price` |
|---------------------|------------------|
| Must JOIN `events` to calculate revenue | Direct SUM on `bookings.total_price` |
| If event price changes, historical booking price changes retroactively → disputes | Immutable; customer paid this exact amount |
| Cannot handle discounts, promo codes, surge pricing | Each booking has its own price snapshot |
| Slower analytics queries (JOIN required) | Fast aggregation on single table |

**Consistency Check:**
```sql
-- Verify total_price matches tickets × current event price (should fail if price changed)
SELECT b.id FROM bookings b
JOIN events e ON b.event_id = e.id
WHERE b.total_price != b.tickets * e.ticket_price;
```

---

### 4.3 Seat Count Consistency Under Concurrency

**Problem:** 5 seats, 20 parallel bookings → how to guarantee exactly 5 succeed without overselling?

**Solution:** Atomic `UPDATE ... WHERE` pattern (from architecture doc).

**Database Mechanism:**
1. **Row-level locking:** PostgreSQL's `UPDATE` implicitly locks the `events` row during the transaction
2. **Conditional update:** `WHERE seats_available >= <tickets>` checks availability **after** acquiring lock
3. **Atomic decrement:** `SET seats_available = seats_available - <tickets>` happens in one operation
4. **Verification:** Check affected rows; if 0, booking failed

**SQL Pattern:**
```sql
-- Booking service executes this atomically
UPDATE events
SET seats_available = seats_available - 3  -- booking 3 tickets
WHERE id = 123 AND seats_available >= 3
RETURNING seats_available;

-- If RETURNING returns NULL or no rows → failed (not enough seats)
-- If RETURNING returns a number → succeeded, insert booking record
```

**Why This Works:**
| Concurrency Scenario | Outcome |
|---------------------|---------|
| 5 seats, 5 sequential requests for 1 seat | All 5 succeed; `seats_available` goes 5→4→3→2→1→0 |
| 5 seats, 20 parallel requests for 1 seat | First 5 acquire locks and succeed; remaining 15 fail `WHERE` clause |
| 5 seats, 2 parallel requests for 3 seats | First request succeeds (5→2); second fails `WHERE seats_available >= 3` (2 < 3) |

**Failsafe:** `CHECK (seats_available >= 0)` constraint prevents negative values if logic bug occurs.

---

### 4.4 Event Deletion: Soft Delete Pattern

**Decision:** Use **soft delete** for events instead of hard delete.

**Approach:**
1. Add `deleted_at TIMESTAMPTZ NULL` column to `events` (migration)
2. `ON DELETE RESTRICT` on foreign key prevents accidental hard deletes
3. Admin "delete" action sets `deleted_at = NOW()` instead of `DELETE FROM events`
4. Application queries filter `WHERE deleted_at IS NULL` by default
5. Bookings remain intact; "deleted" event is hidden from search but accessible via direct link

**Rationale:**
| Soft Delete | Hard Delete |
|------------|------------|
| Bookings remain valid; users can view their tickets | Breaks foreign key; would need `ON DELETE CASCADE` → data loss |
| Revenue/audit trail preserved | Financial records lost |
| Reversible (set `deleted_at = NULL`) | Irreversible |
| Analytics still work (include deleted events in historical reports) | Skews metrics |
| Legal compliance (retain transaction records) | Potential violations |

**Alternative Considered:** `ON DELETE CASCADE` on bookings foreign key
**Rejected Because:** Silently deletes all bookings when event is removed; breaks audit trail; users lose ticket proof; no way to recover.

---

### 4.5 Cancelled Bookings: Seat Restoration

**Decision:** When booking is cancelled, increment `events.seats_available` immediately.

**Mechanism:**
```sql
-- Transaction in booking service
BEGIN;

-- 1. Mark booking as cancelled
UPDATE bookings
SET status = 'cancelled', cancelled_at = NOW()
WHERE id = 456 AND status = 'confirmed'
RETURNING tickets, event_id;

-- 2. Restore seats to event (atomic)
UPDATE events
SET seats_available = seats_available + <returned_tickets>
WHERE id = <event_id>;

COMMIT;
```

**Concurrency Safety:**
- Both `UPDATE`s acquire row locks
- If cancellation succeeds, seat restoration is guaranteed (transaction boundary)
- If event is deleted (soft delete), `seats_available` update still succeeds

**Edge Case:** What if event is fully booked, then someone cancels?
- Seats immediately available for new bookings
- Race condition between cancellation and new booking is acceptable (fair first-come-first-served)

---

## 5. Future Tables (Phase 4)

### 5.1 `idempotency_keys` Table

**Purpose:** Prevent duplicate bookings from retried API requests (network failures, user double-clicks).

**Columns:**
| Column | Type | Why |
|--------|------|-----|
| `id` | `BIGSERIAL` | Primary key |
| `idempotency_key` | `VARCHAR(255)` | Client-generated UUID (sent in `Idempotency-Key` header) |
| `user_id` | `BIGINT` | Foreign key to `users`; ensures key is scoped per user |
| `endpoint` | `VARCHAR(100)` | API endpoint (e.g., `POST /bookings`) |
| `response_status` | `INTEGER` | HTTP status code (200, 400, 500) |
| `response_body` | `JSONB` | Cached response payload |
| `created_at` | `TIMESTAMPTZ` | When request was first processed |
| `expires_at` | `TIMESTAMPTZ` | TTL for cleanup (24 hours) |

**Constraints:**
- `UNIQUE (user_id, idempotency_key, endpoint)`
- `CHECK (expires_at > created_at)`
- Index: `CREATE INDEX idx_idempotency_expires ON idempotency_keys (expires_at);` (for cleanup job)

**Workflow:**
1. Client sends `POST /bookings` with `Idempotency-Key: <uuid>`
2. Backend checks `idempotency_keys` table
3. If key exists → return cached response (no duplicate booking)
4. If key doesn't exist → process booking, store key + response, return response

---

### 5.2 `outbox_events` Table

**Purpose:** Transactional outbox pattern for reliable event publishing (send emails, update analytics, trigger webhooks).

**Columns:**
| Column | Type | Why |
|--------|------|-----|
| `id` | `BIGSERIAL` | Primary key |
| `aggregate_type` | `VARCHAR(50)` | Entity type (`booking`, `event`, `user`) |
| `aggregate_id` | `BIGINT` | Entity ID (e.g., `booking.id`) |
| `event_type` | `VARCHAR(100)` | Event name (`booking.created`, `booking.cancelled`) |
| `payload` | `JSONB` | Event data (booking details, user email, etc.) |
| `created_at` | `TIMESTAMPTZ` | When event was inserted |
| `processed_at` | `TIMESTAMPTZ NULL` | When event was successfully published (NULL = pending) |
| `retry_count` | `INTEGER` | Number of publish attempts (for dead-letter queue) |

**Constraints:**
- `CHECK (retry_count >= 0)`
- Index: `CREATE INDEX idx_outbox_pending ON outbox_events (processed_at) WHERE processed_at IS NULL;` (fetch unprocessed events)

**Workflow:**
1. Booking service creates booking + inserts outbox event in **same transaction**
2. Background worker polls `WHERE processed_at IS NULL`
3. Worker publishes to message queue (Celery/RabbitMQ)
4. On success, `UPDATE processed_at = NOW()`
5. On failure, increment `retry_count`; if `retry_count > 5`, move to dead-letter queue

**Why Not Immediate Publishing?**
- If DB commit succeeds but message queue fails → inconsistent state
- Outbox ensures event is published **exactly once** (at-least-once with idempotency)

---

### 5.3 `tickets` Table (QR Token)

**Purpose:** Generate unique QR code per ticket for entry verification.

**Columns:**
| Column | Type | Why |
|--------|------|-----|
| `id` | `BIGSERIAL` | Primary key |
| `booking_id` | `BIGINT` | Foreign key to `bookings`; links ticket to booking |
| `ticket_number` | `VARCHAR(50)` | Unique ticket identifier (e.g., `EVT123-TKT001`) |
| `qr_token` | `VARCHAR(255)` | HMAC-signed hash (`SHA256(booking_id + ticket_number + secret_key)`) |
| `is_scanned` | `BOOLEAN` | Whether ticket was used for entry (prevents double-entry) |
| `scanned_at` | `TIMESTAMPTZ NULL` | When ticket was scanned at venue |
| `created_at` | `TIMESTAMPTZ` | When ticket was generated |

**Constraints:**
- `UNIQUE (ticket_number)`
- `UNIQUE (qr_token)` — prevents forgery
- `FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE RESTRICT`
- `CHECK ((is_scanned = TRUE AND scanned_at IS NOT NULL) OR (is_scanned = FALSE AND scanned_at IS NULL))`

**QR Token Generation:**
```python
qr_token = hmac.new(
    key=SECRET_KEY.encode(),
    msg=f"{booking_id}:{ticket_number}".encode(),
    digestmod=hashlib.sha256
).hexdigest()
```

**Verification Flow:**
1. User shows QR code at venue
2. Scanner decodes QR → extracts `ticket_number` + `qr_token`
3. Backend fetches ticket by `ticket_number`
4. Recompute expected HMAC from DB data
5. If `qr_token` matches → valid; mark `is_scanned = TRUE`
6. If already scanned → reject (duplicate entry attempt)

**Relationship to Bookings:**
- 1 booking → N tickets (one per seat booked)
- If booking is cancelled, tickets remain in DB but marked invalid via `bookings.status`

---

## 6. Schema Evolution

### Migration Order
1. **Phase 1 (MVP):** `users`, `events`, `bookings` (this document)
2. **Phase 2:** Add `deleted_at` to `events` (soft delete)
3. **Phase 3:** Add `idempotency_keys` table (reliability)
4. **Phase 4:** Add `outbox_events` table (event publishing)
5. **Phase 5:** Add `tickets` table (QR code verification)

### Alembic Migration Notes
- Always include `down` migration (reversibility)
- Test migrations on staging DB before production
- Use `batch_alter_table` for PostgreSQL compatibility
- Run data migrations separately from schema migrations
- Never auto-generate migrations for `CHECK` constraints (review manually)

---

## 7. Summary

**Core Principles:**
1. **Atomicity:** Use conditional `UPDATE` for booking concurrency
2. **Immutability:** Store `total_price` at booking time (never recompute from events)
3. **Auditability:** Keep cancelled bookings; use soft delete for events
4. **Safety:** DB-level constraints (CHECK, FK) as last line of defense
5. **Performance:** Strategic indexes for search filters

**Concurrency Guarantees:**
- `CHECK (seats_available >= 0)` prevents overselling at DB level
- Atomic `UPDATE ... WHERE` ensures exactly N bookings succeed for N seats
- Foreign key `RESTRICT` prevents orphaned bookings

**Next Steps:**
1. Review this design with team
2. Create Alembic migration files
3. Set up Testcontainers with this schema
4. Write TDD tests against real PostgreSQL instance
