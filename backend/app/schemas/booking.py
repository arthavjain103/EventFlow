"""
Booking Schemas

Pydantic models for booking requests and responses.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class BookingCreateRequest(BaseModel):
    """Request schema for creating a booking."""
    
    tickets: int = Field(..., gt=0)


class AddSeatsRequest(BaseModel):
    """Request schema for adding seats to an event."""

    seats: int = Field(..., gt=0)


class BookingResponse(BaseModel):
    """Response schema for booking data."""
    
    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: int
    status: str
    booked_at: datetime
    cancelled_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class AdminBookingResponse(BaseModel):
    """Booking row for the admin bookings table (includes owner + event)."""

    id: int
    user_id: int
    user_email: str
    event_id: int
    event_name: str
    tickets: int
    total_price: int
    status: str
    booked_at: datetime
    cancelled_at: Optional[datetime] = None


class AdminBookingsPage(BaseModel):
    """Paginated list of bookings for admin views."""

    items: list[AdminBookingResponse]
    total: int
    limit: int
    offset: int
