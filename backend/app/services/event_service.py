"""
Event Service

Business logic for event management.
"""
from datetime import datetime, date, timezone
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.event_repository import EventRepository
from app.repositories.booking_repository import BookingRepository
from app.models.event import Event
from app.models.booking import Booking


class EventService:
    """Service for event operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.event_repo = EventRepository(db)
        self.booking_repo = BookingRepository(db)
    
    async def create_event(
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
            
        Raises:
            HTTPException: 409 if event_code already exists
        """
        # Check if event code already exists
        existing_event = await self.event_repo.get_by_event_code(event_code)
        if existing_event:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": {
                        "code": "EVENT_CODE_EXISTS",
                        "message": "An event with this event_code already exists"
                    }
                }
            )
        
        # Create event
        event = await self.event_repo.create(
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            description=description,
            image_url=image_url,
            starts_at=starts_at,
            ticket_price=ticket_price,
            seats_available=seats_available
        )
        
        return event
    
    async def get_event_by_id(self, event_id: int) -> Event:
        """
        Get a single event by ID (public endpoint).
        
        Args:
            event_id: Event ID to retrieve
            
        Returns:
            Event instance
            
        Raises:
            HTTPException: 404 if event not found or deleted
        """
        event = await self.event_repo.get_by_id(event_id, include_deleted=False)
        if not event:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "EVENT_NOT_FOUND",
                        "message": "Event not found"
                    }
                }
            )
        return event
    
    async def list_upcoming_events(
        self, 
        limit: int = 50, 
        offset: int = 0
    ) -> list[Event]:
        """
        List upcoming events.
        
        Args:
            limit: Maximum number of results (capped at 100)
            offset: Number of results to skip
            
        Returns:
            List of upcoming events
        """
        # Cap limit at 100
        limit = min(limit, 100)
        
        return await self.event_repo.list_upcoming_events(limit=limit, offset=offset)
    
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
        
        Args:
            q: Search query for event name
            venue: Venue filter
            category: Category filter
            start_date: Minimum event start date
            end_date: Maximum event start date
            min_price: Minimum ticket price
            max_price: Maximum ticket price
            limit: Maximum number of results (capped at 100)
            offset: Number of results to skip
            
        Returns:
            List of matching events
            
        Raises:
            HTTPException: 422 if min_price > max_price
        """
        # Validate price range
        if min_price is not None and max_price is not None and min_price > max_price:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "min_price cannot be greater than max_price"
                    }
                }
            )
        
        # Cap limit at 100
        limit = min(limit, 100)
        
        return await self.event_repo.search_events(
            q=q,
            venue=venue,
            category=category,
            start_date=start_date,
            end_date=end_date,
            min_price=min_price,
            max_price=max_price,
            limit=limit,
            offset=offset
        )
    
    async def update_event(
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
    ) -> Event:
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
            Updated Event instance
            
        Raises:
            HTTPException: 404 if event not found
            HTTPException: 409 if event_code conflicts with another event
        """
        # Check if event exists
        event = await self.event_repo.get_by_id(event_id)
        if not event:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "EVENT_NOT_FOUND",
                        "message": "Event not found"
                    }
                }
            )
        
        # Check if event_code conflicts with another event
        if event_code != event.event_code:
            existing_event = await self.event_repo.get_by_event_code(event_code)
            if existing_event and existing_event.id != event_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "error": {
                            "code": "EVENT_CODE_EXISTS",
                            "message": "An event with this event_code already exists"
                        }
                    }
                )
        
        # Update event
        updated_event = await self.event_repo.update(
            event_id=event_id,
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            description=description,
            image_url=image_url,
            starts_at=starts_at,
            ticket_price=ticket_price,
            seats_available=seats_available
        )
        
        return updated_event
    
    async def delete_event(self, event_id: int) -> None:
        """
        Soft delete an event.
        
        Args:
            event_id: Event ID to delete
            
        Raises:
            HTTPException: 404 if event not found or already deleted
        """
        success = await self.event_repo.soft_delete(event_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "EVENT_NOT_FOUND",
                        "message": "Event not found"
                    }
                }
            )
    
    async def add_seats(self, event_id: int, seats: int) -> Event:
        """
        Atomically increase seats_available for an event.

        Args:
            event_id: ID of the event to update
            seats: Number of seats to add (must be > 0)

        Returns:
            Updated Event instance

        Raises:
            HTTPException 404: event not found or deleted
        """
        updated = await self.event_repo.increment_seats_atomic(event_id, seats)
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "EVENT_NOT_FOUND",
                        "message": "Event not found",
                    }
                },
            )
        
        # Commit transaction to ensure atomicity
        await self.db.commit()
        
        return updated

    async def book_event(
        self,
        event_id: int,
        user_id: int,
        tickets: int
    ) -> Booking:
        """
        Book tickets for an event.
        
        Uses atomic UPDATE to prevent overselling and validate event hasn't started.
        Transaction is committed by the service layer for proper boundary management.
        
        Args:
            event_id: Event ID to book
            user_id: User ID making the booking
            tickets: Number of tickets to book
            
        Returns:
            Created Booking instance
            
        Raises:
            HTTPException: 404 if event not found or deleted
            HTTPException: 400 if event has already started
            HTTPException: 409 if insufficient seats available
        """
        # Get event (non-deleted only) for initial validation
        event = await self.event_repo.get_by_id(event_id, include_deleted=False)
        if not event:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "EVENT_NOT_FOUND",
                        "message": "Event not found"
                    }
                }
            )
        
        # Normalize timezone
        starts_at = event.starts_at
        if starts_at.tzinfo is None:
            starts_at = starts_at.replace(tzinfo=timezone.utc)
        
        # Check if event has started
        if starts_at <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": {
                        "code": "EVENT_STARTED",
                        "message": "Cannot book tickets for an event that has already started"
                    }
                }
            )
        
        # Calculate total price at booking time
        total_price = event.ticket_price * tickets
        
        # Atomically decrement seats and re-validate start time
        # This prevents race condition where event start time changes between check and update
        updated_event = await self.event_repo.decrement_seats_atomic(
            event_id, 
            tickets,
            check_not_started=True
        )
        
        if not updated_event:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": {
                        "code": "INSUFFICIENT_SEATS",
                        "message": f"Not enough seats available. Requested: {tickets} tickets"
                    }
                }
            )
        
        # Create booking
        booking = await self.booking_repo.create(
            user_id=user_id,
            event_id=event_id,
            tickets=tickets,
            total_price=total_price
        )
        
        # Commit transaction to ensure atomicity
        await self.db.commit()
        
        return booking

