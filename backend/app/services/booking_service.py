"""
Booking Service

Business logic for booking management (listing, cancellation).
"""
from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository
from app.models.booking import Booking


class BookingService:
    """Service for booking operations."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.booking_repo = BookingRepository(db)
        self.event_repo = EventRepository(db)

    async def list_my_bookings(self, user_id: int) -> list[Booking]:
        """Return all bookings for the authenticated user, newest first."""
        return await self.booking_repo.list_by_user(user_id)

    async def list_all_bookings_admin(
        self,
        search: str | None = None,
        status_filter: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[tuple[Booking, str, str]], int]:
        """Admin: all bookings with owner/event, filtered + paginated."""
        return await self.booking_repo.list_all_admin(
            search=search,
            status_filter=status_filter,
            limit=limit,
            offset=offset,
        )

    async def cancel_booking(self, booking_id: int, requesting_user_id: int) -> Booking:
        """
        Cancel a confirmed booking.

        Atomically:
          1. Flip booking.status → 'cancelled' (only if still 'confirmed')
          2. Restore seats_available on the event (seats_available + tickets)

        Both happen in the same transaction which is committed by the service layer.

        Args:
            booking_id: ID of the booking to cancel
            requesting_user_id: ID of the user making the request

        Returns:
            Updated Booking instance

        Raises:
            HTTPException 401: no token (handled by dependency)
            HTTPException 403: not the booking owner
            HTTPException 404: booking not found
            HTTPException 400: event already started
            HTTPException 409: booking already cancelled
        """
        # Fetch booking
        booking = await self.booking_repo.get_by_id(booking_id)
        if booking is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "BOOKING_NOT_FOUND", "message": "Booking not found"}},
            )

        # Ownership check — admin who is not the owner also gets 403
        if booking.user_id != requesting_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": {"code": "FORBIDDEN", "message": "Not your booking"}},
            )

        # Already cancelled?
        if booking.status == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": {"code": "ALREADY_CANCELLED", "message": "Booking is already cancelled"}},
            )

        # Check the event hasn't started (can't cancel tickets to a past event)
        event = await self.event_repo.get_by_id(booking.event_id, include_deleted=True)
        if event is not None:
            starts_at = event.starts_at
            if starts_at.tzinfo is None:
                starts_at = starts_at.replace(tzinfo=timezone.utc)
            if starts_at <= datetime.now(timezone.utc):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "error": {
                            "code": "EVENT_STARTED",
                            "message": "Cannot cancel a booking for an event that has already started",
                        }
                    },
                )

        # Atomically cancel the booking (only succeeds if still confirmed)
        cancelled = await self.booking_repo.cancel_atomic(booking_id)
        if cancelled is None:
            # Another concurrent request won the race
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": {"code": "ALREADY_CANCELLED", "message": "Booking is already cancelled"}},
            )

        # Atomically restore seats — same transaction as the cancel
        await self.event_repo.increment_seats_atomic(booking.event_id, booking.tickets)
        
        # Commit transaction to ensure atomicity
        await self.db.commit()

        return cancelled
