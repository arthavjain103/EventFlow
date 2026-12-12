"""
Booking Repository

Data access layer for booking operations.
"""
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy import select, update, and_, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User


class BookingRepository:
    """Repository for booking database operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        user_id: int,
        event_id: int,
        tickets: int,
        total_price: int,
    ) -> Booking:
        """Create a confirmed booking."""
        booking = Booking(
            user_id=user_id,
            event_id=event_id,
            tickets=tickets,
            total_price=total_price,
            status="confirmed",
        )
        self.db.add(booking)
        await self.db.flush()
        await self.db.refresh(booking)
        return booking

    async def get_by_id(self, booking_id: int) -> Optional[Booking]:
        """Get a booking by primary key."""
        result = await self.db.execute(
            select(Booking).where(Booking.id == booking_id)
        )
        return result.scalar_one_or_none()

    async def list_by_user(self, user_id: int) -> list[Booking]:
        """Return all bookings for a user, newest first."""
        result = await self.db.execute(
            select(Booking)
            .where(Booking.user_id == user_id)
            .order_by(Booking.booked_at.desc())
        )
        return list(result.scalars().all())

    async def list_all_admin(
        self,
        search: Optional[str] = None,
        status_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[tuple[Booking, str, str]], int]:
        """
        Return all bookings (newest first) with owner email + event name,
        optionally filtered by status and a case-insensitive search over
        user email / event name. Returns (rows, total_matching).
        """
        base = (
            select(Booking, User.email, Event.name)
            .join(User, Booking.user_id == User.id)
            .join(Event, Booking.event_id == Event.id)
        )
        count_base = (
            select(func.count(Booking.id))
            .join(User, Booking.user_id == User.id)
            .join(Event, Booking.event_id == Event.id)
        )

        conditions = []
        if status_filter:
            conditions.append(Booking.status == status_filter)
        if search:
            # Escape LIKE wildcards so user input matches literally.
            escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            conditions.append(
                or_(
                    User.email.ilike(pattern, escape="\\"),
                    Event.name.ilike(pattern, escape="\\"),
                )
            )

        if conditions:
            base = base.where(and_(*conditions))
            count_base = count_base.where(and_(*conditions))

        total = (await self.db.execute(count_base)).scalar_one()
        result = await self.db.execute(
            base.order_by(Booking.booked_at.desc(), Booking.id.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = [(booking, email, name) for booking, email, name in result.all()]
        return rows, total

    async def cancel_atomic(self, booking_id: int) -> Optional[Booking]:
        """
        Atomically flip status to 'cancelled'.

        Uses UPDATE … WHERE status='confirmed' so only the first concurrent
        caller wins; subsequent callers get None back.

        Returns the updated Booking on success, None if already cancelled or
        not found.
        """
        stmt = (
            update(Booking)
            .where(
                and_(
                    Booking.id == booking_id,
                    Booking.status == "confirmed",
                )
            )
            .values(
                status="cancelled",
                cancelled_at=datetime.now(timezone.utc),
            )
            .returning(Booking)
        )
        result = await self.db.execute(stmt)
        booking = result.scalar_one_or_none()
        if booking:
            await self.db.refresh(booking)
        return booking
