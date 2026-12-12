"""
Booking Model

SQLAlchemy ORM model for bookings table.
"""
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Integer, BigInteger, DateTime, CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.user import Base


class Booking(Base):
    """
    Booking model for managing event bookings.
    
    Columns match docs/database-design.md specification.
    """
    __tablename__ = "bookings"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("events.id", ondelete="RESTRICT"), nullable=False, index=True)
    tickets: Mapped[int] = mapped_column(Integer, nullable=False)
    total_price: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="confirmed")
    booked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None
    )
    
    __table_args__ = (
        CheckConstraint("tickets > 0", name="check_tickets_positive"),
        CheckConstraint("total_price >= 0", name="check_total_price_non_negative"),
        CheckConstraint("status IN ('confirmed', 'cancelled')", name="check_status_valid"),
        CheckConstraint(
            "(status = 'cancelled' AND cancelled_at IS NOT NULL) OR (status = 'confirmed' AND cancelled_at IS NULL)",
            name="check_cancelled_at_consistency"
        ),
    )
    
    def __repr__(self) -> str:
        return f"<Booking(id={self.id}, user_id={self.user_id}, event_id={self.event_id}, tickets={self.tickets})>"
