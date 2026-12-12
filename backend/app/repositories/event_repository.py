"""
Event Repository

Data access layer for event operations.
"""
from typing import Optional
from datetime import datetime, date, timezone
from sqlalchemy import select, func, or_, and_, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from app.models.event import Event


class EventRepository:
    """Repository for event database operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    def _base_active_query(self) -> Select:
        """
        Base query for active (non-deleted, upcoming) events.
        
        Returns:
            SQLAlchemy Select query with common filters
        """
        return select(Event).where(
            and_(
                Event.starts_at > datetime.now(timezone.utc),
                Event.deleted_at.is_(None)
            )
        )
    
    async def create(
        self,
        event_code: str,
        name: str,
        venue: str,
        category: str,
        starts_at: datetime,
        ticket_price: int,
        seats_available: int,
        description: Optional[str] = None,
        image_url: Optional[str] = None
    ) -> Event:
        """
        Create a new event.
        
        Args:
            event_code: Unique event code
            name: Event name
            venue: Event venue
            category: Event category
            starts_at: Event start datetime
            ticket_price: Ticket price in paise
            seats_available: Number of available seats
            
        Returns:
            Created Event instance
        """
        event = Event(
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            description=description,
            image_url=image_url,
            starts_at=starts_at,
            ticket_price=ticket_price,
            seats_available=seats_available,
        )
        self.db.add(event)
        await self.db.flush()
        await self.db.refresh(event)
        return event
    
    async def get_by_event_code(self, event_code: str) -> Optional[Event]:
        """
        Get event by event code.
        
        Args:
            event_code: Event code to search for
            
        Returns:
            Event if found, None otherwise
        """
        result = await self.db.execute(
            select(Event).where(Event.event_code == event_code)
        )
        return result.scalar_one_or_none()
    
    async def get_by_id(self, event_id: int, include_deleted: bool = False) -> Optional[Event]:
        """
        Get event by ID.
        
        Args:
            event_id: Event ID
            include_deleted: If False, exclude soft-deleted events
            
        Returns:
            Event if found, None otherwise
        """
        query = select(Event).where(Event.id == event_id)
        
        if not include_deleted:
            query = query.where(Event.deleted_at.is_(None))
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def list_upcoming_events(
        self, 
        limit: int = 50, 
        offset: int = 0
    ) -> list[Event]:
        """
        List upcoming events (not deleted, starts_at in future).
        
        Args:
            limit: Maximum number of results
            offset: Number of results to skip
            
        Returns:
            List of upcoming events ordered by starts_at
        """
        query = (
            self._base_active_query()
            .order_by(Event.starts_at)
            .limit(limit)
            .offset(offset)
        )
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def search_events(
        self,
        q: Optional[str] = None,
        venue: Optional[str] = None,
        category: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        min_price: Optional[int] = None,
        max_price: Optional[int] = None,
        limit: int = 50,
        offset: int = 0
    ) -> list[Event]:
        """
        Search events with filters.
        
        Uses parameterized SQLAlchemy queries (no raw SQL).
        All filters are combined with AND logic.
        
        Args:
            q: Search query for event name (case-insensitive partial match)
            venue: Venue filter (case-insensitive partial match)
            category: Category filter (exact match)
            start_date: Minimum event start date (inclusive)
            end_date: Maximum event start date (inclusive)
            min_price: Minimum ticket price in paise (inclusive)
            max_price: Maximum ticket price in paise (inclusive)
            limit: Maximum number of results
            offset: Number of results to skip
            
        Returns:
            List of matching events ordered by starts_at
        """
        # Start with base active events query
        query = self._base_active_query()
        
        # Apply filters (all use parameterized queries, no SQL injection risk)
        if q:
            query = query.where(Event.name.ilike(f"%{q}%"))
        
        if venue:
            query = query.where(Event.venue.ilike(f"%{venue}%"))
        
        if category:
            query = query.where(Event.category == category)
        
        if start_date:
            query = query.where(func.date(Event.starts_at) >= start_date)
        
        if end_date:
            query = query.where(func.date(Event.starts_at) <= end_date)
        
        if min_price is not None:
            query = query.where(Event.ticket_price >= min_price)
        
        if max_price is not None:
            query = query.where(Event.ticket_price <= max_price)
        
        # Apply ordering and pagination
        query = query.order_by(Event.starts_at).limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update(
        self,
        event_id: int,
        event_code: str,
        name: str,
        venue: str,
        category: str,
        starts_at: datetime,
        ticket_price: int,
        seats_available: int,
        description: Optional[str] = None,
        image_url: Optional[str] = None
    ) -> Optional[Event]:
        """
        Update an event.
        
        Args:
            event_id: Event ID to update
            event_code: Updated event code
            name: Updated event name
            venue: Updated venue
            category: Updated category
            starts_at: Updated start time
            ticket_price: Updated ticket price
            seats_available: Updated seats available
            
        Returns:
            Updated Event if found, None otherwise
        """
        event = await self.get_by_id(event_id)
        if not event:
            return None
        
        event.event_code = event_code
        event.name = name
        event.venue = venue
        event.category = category
        event.description = description
        event.image_url = image_url
        event.starts_at = starts_at
        event.ticket_price = ticket_price
        event.seats_available = seats_available
        
        await self.db.flush()
        await self.db.refresh(event)
        return event
    
    async def soft_delete(self, event_id: int) -> bool:
        """
        Soft delete an event (set deleted_at timestamp).
        
        Args:
            event_id: Event ID to delete
            
        Returns:
            True if deleted, False if not found or already deleted
        """
        event = await self.get_by_id(event_id, include_deleted=False)
        if not event:
            return False
        
        event.deleted_at = datetime.now(timezone.utc)
        await self.db.flush()
        return True
    
    async def decrement_seats_atomic(
        self,
        event_id: int,
        tickets: int,
        check_not_started: bool = False
    ) -> Optional[Event]:
        """
        Atomically decrement seats_available.

        Uses UPDATE ... WHERE to ensure atomic operation and prevent overselling.
        
        Args:
            event_id: Event ID
            tickets: Number of tickets to decrement
            check_not_started: If True, also verify starts_at > NOW() in the WHERE clause
                              to prevent race conditions with admin updates
        
        Returns:
            Updated Event if successful, None if conditions not met
        """
        conditions = [
            Event.id == event_id,
            Event.deleted_at.is_(None),
            Event.seats_available >= tickets
        ]
        
        # Add database-level start time check to prevent race conditions
        # Use func.now() for database-side comparison to avoid timezone issues
        if check_not_started:
            conditions.append(Event.starts_at > func.now())
        
        stmt = (
            update(Event)
            .where(and_(*conditions))
            .values(seats_available=Event.seats_available - tickets)
            .returning(Event)
        )
        result = await self.db.execute(stmt)
        event = result.scalar_one_or_none()
        if event:
            await self.db.refresh(event)
        return event

    async def increment_seats_atomic(self, event_id: int, seats: int) -> Optional[Event]:
        """
        Atomically increment seats_available by `seats`.

        Uses UPDATE ... SET seats_available = seats_available + :n so that
        concurrent bookings and add-seat calls never lose an update.

        Returns the updated Event, or None if not found / deleted.
        """
        stmt = (
            update(Event)
            .where(
                and_(
                    Event.id == event_id,
                    Event.deleted_at.is_(None),
                )
            )
            .values(seats_available=Event.seats_available + seats)
            .returning(Event)
        )
        result = await self.db.execute(stmt)
        event = result.scalar_one_or_none()
        if event:
            await self.db.refresh(event)
        return event

