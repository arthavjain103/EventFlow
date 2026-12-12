# Migration Notes

## Events Table - Soft Delete Column

### Migration: Add `deleted_at` column

**Purpose:** Enable soft delete pattern for events. Deleted events remain in database but are hidden from public queries.

**Changes:**
- Add `deleted_at TIMESTAMPTZ NULL DEFAULT NULL` column to `events` table
- Add index on `deleted_at` for filtering
- Update queries to filter `WHERE deleted_at IS NULL`

**Benefits:**
- Preserves booking history (foreign key integrity)
- Audit trail for deletions
- Reversible operations (can "undelete")
- Analytics on deleted events

**Alembic Migration:**

```python
"""add soft delete to events

Revision ID: 002_add_soft_delete
Revises: 001_initial
Create Date: 2024-01-XX
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '002_add_soft_delete'
down_revision = '001_initial'
branch_labels = None
depends_on = None


def upgrade():
    # Add deleted_at column
    op.add_column('events', 
        sa.Column('deleted_at', 
                  sa.DateTime(timezone=True), 
                  nullable=True, 
                  server_default=None)
    )
    
    # Add index for soft delete queries
    op.create_index(
        'idx_events_deleted_at', 
        'events', 
        ['deleted_at']
    )


def downgrade():
    op.drop_index('idx_events_deleted_at', table_name='events')
    op.drop_column('events', 'deleted_at')
```

## Bookings Table Creation

### Migration: Create `bookings` table

**Purpose:** Store event bookings with atomicity guarantees.

**Alembic Migration:**

```python
"""create bookings table

Revision ID: 003_create_bookings
Revises: 002_add_soft_delete
Create Date: 2024-01-XX
"""
from alembic import op
import sqlalchemy as sa

revision = '003_create_bookings'
down_revision = '002_add_soft_delete'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'bookings',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('event_id', sa.BigInteger(), nullable=False),
        sa.Column('tickets', sa.Integer(), nullable=False),
        sa.Column('total_price', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='confirmed'),
        sa.Column('booked_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
        
        # Primary key
        sa.PrimaryKeyConstraint('id'),
        
        # Foreign keys with ON DELETE RESTRICT
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['event_id'], ['events.id'], ondelete='RESTRICT'),
        
        # CHECK constraints
        sa.CheckConstraint('tickets > 0', name='check_tickets_positive'),
        sa.CheckConstraint('total_price >= 0', name='check_total_price_non_negative'),
        sa.CheckConstraint("status IN ('confirmed', 'cancelled')", name='check_status_valid'),
        sa.CheckConstraint(
            "(status = 'cancelled' AND cancelled_at IS NOT NULL) OR (status = 'confirmed' AND cancelled_at IS NULL)",
            name='check_cancelled_at_consistency'
        ),
    )
    
    # Indexes
    op.create_index('idx_bookings_user_id', 'bookings', ['user_id'])
    op.create_index('idx_bookings_event_id', 'bookings', ['event_id'])


def downgrade():
    op.drop_index('idx_bookings_event_id', table_name='bookings')
    op.drop_index('idx_bookings_user_id', table_name='bookings')
    op.drop_table('bookings')
```

## Recommended Indexes Migration

### Migration: Add performance indexes

**Purpose:** Optimize search and filtering queries.

```python
"""add performance indexes

Revision ID: 004_add_indexes
Revises: 003_create_bookings
Create Date: 2024-01-XX
"""
from alembic import op

revision = '004_add_indexes'
down_revision = '003_create_bookings'
branch_labels = None
depends_on = None


def upgrade():
    # Events table indexes for search
    op.create_index('idx_events_starts_at', 'events', ['starts_at'])
    op.create_index('idx_events_category', 'events', ['category'])
    op.create_index('idx_events_ticket_price', 'events', ['ticket_price'])
    op.create_index('idx_events_venue', 'events', ['venue'])
    op.create_index('idx_events_name', 'events', ['name'])
    
    # Composite index for main listing query
    op.create_index(
        'idx_events_active_upcoming', 
        'events', 
        ['deleted_at', 'starts_at']
    )


def downgrade():
    op.drop_index('idx_events_active_upcoming', table_name='events')
    op.drop_index('idx_events_name', table_name='events')
    op.drop_index('idx_events_venue', table_name='events')
    op.drop_index('idx_events_ticket_price', table_name='events')
    op.drop_index('idx_events_category', table_name='events')
    op.drop_index('idx_events_starts_at', table_name='events')
```

## Production Deployment

### PostgreSQL Considerations

**Use CONCURRENT index creation to avoid locking:**

```sql
-- Instead of normal CREATE INDEX
CREATE INDEX CONCURRENTLY idx_events_starts_at ON events (starts_at);

-- Enable pg_trgm extension for text search
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX CONCURRENTLY idx_events_name_trgm 
ON events USING gin (name gin_trgm_ops);
```

**For large tables:**
1. Create indexes during low-traffic periods
2. Use CONCURRENTLY to avoid blocking writes
3. Monitor `pg_stat_progress_create_index` for progress
4. Test on staging first

### Rollback Plan

If migration fails or causes performance issues:

```bash
# Rollback one migration
alembic downgrade -1

# Rollback to specific revision
alembic downgrade 002_add_soft_delete

# Rollback all
alembic downgrade base
```

### Validation Queries

After migration, verify:

```sql
-- Check column exists
SELECT column_name, data_type, is_nullable 
FROM information_schema.columns 
WHERE table_name = 'events' AND column_name = 'deleted_at';

-- Check indexes
SELECT indexname, indexdef 
FROM pg_indexes 
WHERE tablename = 'events';

-- Check constraints
SELECT constraint_name, constraint_type 
FROM information_schema.table_constraints 
WHERE table_name = 'bookings';

-- Test soft delete works
UPDATE events SET deleted_at = NOW() WHERE id = 1;
SELECT * FROM events WHERE deleted_at IS NULL; -- Should exclude id=1
```
