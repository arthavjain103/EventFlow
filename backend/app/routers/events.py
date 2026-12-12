"""
Events Router

API endpoints for event management.
"""
from typing import Optional
from datetime import date
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.event import EventCreateRequest, EventResponse
from app.schemas.booking import BookingCreateRequest, BookingResponse, AddSeatsRequest
from app.services.event_service import EventService
from app.dependencies import require_admin, get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    request: EventCreateRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin)
) -> EventResponse:
    """
    Create a new event (Admin only).
    
    - **event_code**: Unique event identifier (1-50 chars)
    - **name**: Event name (1-200 chars)
    - **venue**: Event venue (1-200 chars)
    - **category**: Event category (1-50 chars)
    - **starts_at**: Event start datetime (must be in future)
    - **ticket_price**: Price in paise (must be >= 0)
    - **seats_available**: Available seats (must be >= 0)
    
    Returns:
        Created event data
        
    Raises:
        401: Not authenticated
        403: Not an admin
        409: Event code already exists
        422: Validation error
    """
    event_service = EventService(db)
    event = await event_service.create_event(
        event_code=request.event_code,
        name=request.name,
        venue=request.venue,
        category=request.category,
        description=request.description,
        image_url=request.image_url,
        starts_at=request.starts_at,
        ticket_price=request.ticket_price,
        seats_available=request.seats_available
    )
    
    return EventResponse.model_validate(event)


@router.get("", response_model=list[EventResponse])
async def list_events(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
) -> list[EventResponse]:
    """
    List upcoming events (Public endpoint).
    
    Returns events that:
    - Have not been deleted
    - Start date is in the future
    - Ordered by starts_at (earliest first)
    
    Query Parameters:
    - **limit**: Maximum number of results (default: 50, max: 100)
    - **offset**: Number of results to skip (default: 0)
    
    Returns:
        List of upcoming events
    """
    event_service = EventService(db)
    events = await event_service.list_upcoming_events(limit=limit, offset=offset)
    
    return [EventResponse.model_validate(event) for event in events]


# NOTE: /search must be registered before /{event_id}, otherwise
# Starlette matches "search" as event_id and returns 422.
@router.get("/search", response_model=list[EventResponse])
async def search_events(
    q: Optional[str] = Query(None, description="Search query for event name"),
    venue: Optional[str] = Query(None, description="Venue filter"),
    category: Optional[str] = Query(None, description="Category filter"),
    start_date: Optional[date] = Query(None, description="Minimum event start date"),
    end_date: Optional[date] = Query(None, description="Maximum event start date"),
    min_price: Optional[int] = Query(None, description="Minimum ticket price in paise", ge=0),
    max_price: Optional[int] = Query(None, description="Maximum ticket price in paise", ge=0),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
) -> list[EventResponse]:
    """
    Search events with filters (Public endpoint).
    
    All filters are optional and can be combined (AND logic).
    
    Query Parameters:
    - **q**: Search in event name (case-insensitive partial match)
    - **venue**: Filter by venue (case-insensitive partial match)
    - **category**: Filter by category (exact match)
    - **start_date**: Events starting on or after this date (inclusive)
    - **end_date**: Events starting on or before this date (inclusive)
    - **min_price**: Events with price >= min_price (inclusive)
    - **max_price**: Events with price <= max_price (inclusive)
    - **limit**: Maximum number of results (default: 50, max: 100)
    - **offset**: Number of results to skip (default: 0)
    
    Returns:
        List of matching events ordered by starts_at
        
    Raises:
        422: If min_price > max_price
    """
    event_service = EventService(db)
    events = await event_service.search_events(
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
    
    return [EventResponse.model_validate(event) for event in events]


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    db: AsyncSession = Depends(get_db)
) -> EventResponse:
    """
    Get a single event by ID (Public endpoint).
    
    Args:
        event_id: Event ID to retrieve
        
    Returns:
        Event data
        
    Raises:
        404: Event not found or deleted
    """
    event_service = EventService(db)
    event = await event_service.get_event_by_id(event_id)
    
    return EventResponse.model_validate(event)


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int,
    request: EventCreateRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin)
) -> EventResponse:
    """
    Update an event (Admin only).
    
    Args:
        event_id: Event ID to update
        
    Returns:
        Updated event data
        
    Raises:
        401: Not authenticated
        403: Not an admin
        404: Event not found
        409: Event code conflicts with another event
        422: Validation error
    """
    event_service = EventService(db)
    event = await event_service.update_event(
        event_id=event_id,
        event_code=request.event_code,
        name=request.name,
        venue=request.venue,
        category=request.category,
        description=request.description,
        image_url=request.image_url,
        starts_at=request.starts_at,
        ticket_price=request.ticket_price,
        seats_available=request.seats_available
    )
    
    return EventResponse.model_validate(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin)
) -> None:
    """
    Soft delete an event (Admin only).
    
    Sets deleted_at timestamp. Event will no longer appear in listings.
    Existing bookings remain intact.
    
    Args:
        event_id: Event ID to delete
        
    Raises:
        401: Not authenticated
        403: Not an admin
        404: Event not found or already deleted
    """
    event_service = EventService(db)
    await event_service.delete_event(event_id)


@router.post("/{event_id}/book", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
async def book_event(
    event_id: int,
    request: BookingCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> BookingResponse:
    """
    Book tickets for an event (Authenticated users).
    
    Uses atomic database operation to prevent overselling.
    Total price is calculated and stored at booking time.
    
    Args:
        event_id: Event ID to book
        request: Booking request with number of tickets
        
    Returns:
        Created booking data
        
    Raises:
        401: Not authenticated
        404: Event not found or deleted
        400: Event has already started
        409: Insufficient seats available
        422: Validation error (tickets <= 0)
    """
    event_service = EventService(db)
    # Transaction committed in service layer
    booking = await event_service.book_event(
        event_id=event_id,
        user_id=current_user.id,
        tickets=request.tickets
    )
    
    return BookingResponse.model_validate(booking)


@router.post("/{event_id}/add-seats", response_model=EventResponse)
async def add_seats(
    event_id: int,
    request: AddSeatsRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin),
) -> EventResponse:
    """
    Add seats to an existing event (Admin only).

    Uses an atomic UPDATE … SET seats_available = seats_available + :n
    so concurrent bookings never lose an update.

    Raises:
        401: Not authenticated
        403: Not an admin
        404: Event not found or deleted
        422: seats <= 0
    """
    event_service = EventService(db)
    event = await event_service.add_seats(event_id=event_id, seats=request.seats)
    return EventResponse.model_validate(event)

