# Database Indexes

This document explains which indexes serve which queries in the EventFlow application.

## Events Table Indexes

### Primary Indexes (Already Created)

1. **`event_code` UNIQUE INDEX**
   - **Created by**: `unique=True, index=True` in model
   - **Serves**: 
     - Duplicate event code checking during creation/update
     - Direct event lookup by code
   - **Query**: `WHERE event_code = ?`

2. **`starts_at` INDEX** (Recommended)
   - **Purpose**: Filter upcoming events, sort chronologically
   - **Serves**:
     - GET /api/events (filter `starts_at > NOW()`, ORDER BY `starts_at`)
     - GET /api/events/search (date range filters, ordering)
   - **Query**: 
     - `WHERE starts_at > ?`
     - `WHERE DATE(starts_at) >= ? AND DATE(starts_at) <= ?`
     - `ORDER BY starts_at`
   - **SQL**: `CREATE INDEX idx_events_starts_at ON events (starts_at);`

3. **`deleted_at` INDEX** (Recommended)
   - **Purpose**: Filter non-deleted events (soft delete pattern)
   - **Serves**: All public queries that filter `WHERE deleted_at IS NULL`
   - **Query**: `WHERE deleted_at IS NULL`
   - **SQL**: `CREATE INDEX idx_events_deleted_at ON events (deleted_at);`
   - **Note**: Partial index would be more efficient: 
     ```sql
     CREATE INDEX idx_events_not_deleted ON events (starts_at) WHERE deleted_at IS NULL;
     ```

4. **`name` GIN/GIST INDEX for Full-Text Search** (Optional - PostgreSQL)
   - **Purpose**: Case-insensitive partial text search
   - **Serves**: GET /api/events/search?q=... (name search)
   - **Query**: `WHERE name ILIKE '%search%'`
   - **SQL (PostgreSQL)**: 
     ```sql
     CREATE EXTENSION IF NOT EXISTS pg_trgm;
     CREATE INDEX idx_events_name_trgm ON events USING gin (name gin_trgm_ops);
     ```
   - **Note**: For SQLite, standard B-tree index used: `CREATE INDEX idx_events_name ON events (name);`

5. **`venue` INDEX** (Recommended)
   - **Purpose**: Case-insensitive venue search
   - **Serves**: GET /api/events/search?venue=...
   - **Query**: `WHERE venue ILIKE '%venue%'`
   - **SQL**: `CREATE INDEX idx_events_venue ON events (venue);`

6. **`category` INDEX** (Recommended)
   - **Purpose**: Exact category filtering
   - **Serves**: GET /api/events/search?category=...
   - **Query**: `WHERE category = ?`
   - **SQL**: `CREATE INDEX idx_events_category ON events (category);`

7. **`ticket_price` INDEX** (Recommended)
   - **Purpose**: Price range filtering
   - **Serves**: GET /api/events/search?min_price=...&max_price=...
   - **Query**: `WHERE ticket_price >= ? AND ticket_price <= ?`
   - **SQL**: `CREATE INDEX idx_events_ticket_price ON events (ticket_price);`

### Composite Indexes (Advanced Optimization)

8. **`(deleted_at, starts_at)` Composite** (Highly Recommended)
   - **Purpose**: Combined filter + sort for main query
   - **Serves**: Main event listing query
   - **Query**: `WHERE deleted_at IS NULL AND starts_at > ? ORDER BY starts_at`
   - **SQL**: `CREATE INDEX idx_events_active_upcoming ON events (deleted_at, starts_at);`
   - **Why**: SQLite/PostgreSQL can use this for both filtering and sorting

9. **`(category, starts_at)` Composite** (Optional)
   - **Purpose**: Category filtering with chronological sort
   - **Serves**: "Upcoming concerts" type queries
   - **Query**: `WHERE category = ? AND deleted_at IS NULL AND starts_at > ? ORDER BY starts_at`
   - **SQL**: `CREATE INDEX idx_events_category_starts ON events (category, starts_at) WHERE deleted_at IS NULL;`

### Index Usage by Endpoint

#### GET /api/events
**Query Pattern:**
```sql
SELECT * FROM events 
WHERE deleted_at IS NULL AND starts_at > NOW() 
ORDER BY starts_at 
LIMIT ? OFFSET ?
```
**Indexes Used:**
- Primary: `idx_events_active_upcoming (deleted_at, starts_at)` - covers filter + sort
- Fallback: `idx_events_deleted_at` + `idx_events_starts_at`

#### GET /api/events/search?q=rock&category=concert&min_price=1000&max_price=5000
**Query Pattern:**
```sql
SELECT * FROM events 
WHERE deleted_at IS NULL 
  AND starts_at > NOW()
  AND name ILIKE '%rock%'
  AND category = 'concert'
  AND ticket_price >= 1000 
  AND ticket_price <= 5000
ORDER BY starts_at
LIMIT ? OFFSET ?
```
**Indexes Used:**
- `idx_events_deleted_at` - deleted filter
- `idx_events_name_trgm` - name search (PostgreSQL) or `idx_events_name` (SQLite)
- `idx_events_category` - category filter
- `idx_events_ticket_price` - price range filter
- `idx_events_starts_at` - ordering

**Optimization Note:** Database query planner will choose the most selective index first, then filter remaining rows.

#### PUT /api/events/:id (atomic seat decrement)
**Query Pattern:**
```sql
UPDATE events 
SET seats_available = seats_available - ?
WHERE id = ? AND deleted_at IS NULL AND seats_available >= ?
RETURNING *
```
**Indexes Used:**
- Primary key index on `id` (implicit)
- `idx_events_deleted_at` - soft delete check

#### POST /api/events/:id/book
**Critical Query:**
```sql
-- Atomic decrement prevents overselling
UPDATE events 
SET seats_available = seats_available - ?
WHERE id = ? 
  AND deleted_at IS NULL 
  AND seats_available >= ?
RETURNING *
```
**Concurrency Safety:**
- Database row lock acquired during UPDATE
- WHERE condition ensures seats available
- If multiple requests compete for last seats, only first N succeed
- CHECK constraint `seats_available >= 0` as final safeguard

## Bookings Table Indexes

### Primary Indexes (Already Created)

1. **`user_id` INDEX**
   - **Created by**: `index=True` on foreign key
   - **Serves**: "My bookings" queries
   - **Query**: `WHERE user_id = ?`
   - **SQL**: `CREATE INDEX idx_bookings_user_id ON bookings (user_id);`

2. **`event_id` INDEX**
   - **Created by**: `index=True` on foreign key
   - **Serves**: Event booking list, revenue calculations
   - **Query**: `WHERE event_id = ?`
   - **SQL**: `CREATE INDEX idx_bookings_event_id ON bookings (event_id);`

### Composite Indexes (Optional)

3. **`(user_id, status)` Composite**
   - **Purpose**: Active bookings for a user
   - **Query**: `WHERE user_id = ? AND status = 'confirmed'`
   - **SQL**: 
     ```sql
     CREATE INDEX idx_bookings_user_active 
     ON bookings (user_id, status) 
     WHERE status = 'confirmed';
     ```

4. **`(event_id, status)` Composite**
   - **Purpose**: Event attendance count, revenue
   - **Query**: `WHERE event_id = ? AND status = 'confirmed'`
   - **SQL**: 
     ```sql
     CREATE INDEX idx_bookings_event_confirmed 
     ON bookings (event_id, status) 
     WHERE status = 'confirmed';
     ```

## Performance Guidelines

### When SQLite vs PostgreSQL

**SQLite (Test Environment):**
- Limited full-text search (use LIKE/GLOB, not trigram)
- No partial indexes (WHERE clause in CREATE INDEX ignored)
- Simpler query planning

**PostgreSQL (Production):**
- Advanced indexes: GIN, GIST, partial indexes
- Trigram indexes for fuzzy text search
- Better concurrent write performance
- MVCC for transaction isolation

### Index Trade-offs

**Benefits:**
- Faster SELECT queries (search, filter, sort)
- Faster UPDATE with WHERE conditions

**Costs:**
- Slower INSERT (every index must be updated)
- Slower UPDATE on indexed columns
- Storage overhead (each index stores copy of column data)

**Rule of Thumb:**
- Index foreign keys: Yes (always)
- Index WHERE clause columns: Yes (if queried frequently)
- Index ORDER BY columns: Yes (if large result sets)
- Index low-cardinality columns (status, category): Maybe (depends on selectivity)

### Monitoring Index Usage (PostgreSQL)

```sql
-- Find unused indexes
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
WHERE idx_scan = 0 AND indexname NOT LIKE 'pg_%';

-- Find slow queries missing indexes
SELECT query, calls, total_time, mean_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 20;
```

## Migration Strategy

Indexes should be added in Alembic migrations:

```python
def upgrade():
    op.create_index('idx_events_starts_at', 'events', ['starts_at'])
    op.create_index('idx_events_deleted_at', 'events', ['deleted_at'])
    op.create_index('idx_events_category', 'events', ['category'])
    op.create_index('idx_events_ticket_price', 'events', ['ticket_price'])
    
    # Composite index for main query
    op.create_index(
        'idx_events_active_upcoming', 
        'events', 
        ['deleted_at', 'starts_at']
    )

def downgrade():
    op.drop_index('idx_events_active_upcoming')
    op.drop_index('idx_events_ticket_price')
    op.drop_index('idx_events_category')
    op.drop_index('idx_events_deleted_at')
    op.drop_index('idx_events_starts_at')
```

**Important:** Add indexes CONCURRENTLY in production PostgreSQL to avoid table locks:

```sql
CREATE INDEX CONCURRENTLY idx_events_starts_at ON events (starts_at);
```
