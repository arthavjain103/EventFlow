"""
Bookings Router

API endpoints for booking management.
"""
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.booking import AdminBookingResponse, AdminBookingsPage, BookingResponse
from app.services.booking_service import BookingService
from app.dependencies import get_current_user, require_admin
from app.models.user import User

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.get("", response_model=AdminBookingsPage)
async def all_bookings_admin(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin),
    search: Optional[str] = Query(None, description="Match user email or event name"),
    status_filter: Optional[str] = Query(None, alias="status", description="confirmed | cancelled"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> AdminBookingsPage:
    """
    Return all bookings for admin views, newest first, paginated.

    Raises:
        401: Not authenticated
        403: Not an admin
    """
    service = BookingService(db)
    rows, total = await service.list_all_bookings_admin(
        search=search,
        status_filter=status_filter,
        limit=limit,
        offset=offset,
    )
    items = [
        AdminBookingResponse(
            id=booking.id,
            user_id=booking.user_id,
            user_email=email,
            event_id=booking.event_id,
            event_name=event_name,
            tickets=booking.tickets,
            total_price=booking.total_price,
            status=booking.status,
            booked_at=booking.booked_at,
            cancelled_at=booking.cancelled_at,
        )
        for booking, email, event_name in rows
    ]
    return AdminBookingsPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/me", response_model=list[BookingResponse])
async def my_bookings(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[BookingResponse]:
    """
    Return all bookings for the authenticated user, newest first.

    Includes both confirmed and cancelled bookings.

    Raises:
        401: Not authenticated
    """
    service = BookingService(db)
    bookings = await service.list_my_bookings(current_user.id)
    return [BookingResponse.model_validate(b) for b in bookings]


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
async def cancel_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BookingResponse:
    """
    Cancel a confirmed booking (owner only).

    Atomically:
      - Sets booking.status = 'cancelled'
      - Restores seats_available on the event

    Raises:
        401: Not authenticated
        403: Not the booking owner
        404: Booking not found
        400: Event has already started
        409: Booking already cancelled
    """
    service = BookingService(db)
    # Transaction committed in service layer
    booking = await service.cancel_booking(
        booking_id=booking_id,
        requesting_user_id=current_user.id,
    )
    return BookingResponse.model_validate(booking)
