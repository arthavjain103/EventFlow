"""
Event Schemas

Pydantic models for event requests and responses.
"""
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class EventCreateRequest(BaseModel):
    """Request schema for creating an event."""
    
    event_code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=200)
    venue: str = Field(..., min_length=1, max_length=200)
    category: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = Field(default=None, max_length=5000)
    image_url: Optional[str] = Field(default=None, max_length=500)
    starts_at: datetime
    ticket_price: int = Field(..., ge=0)
    seats_available: int = Field(..., ge=0)
    
    @field_validator("starts_at")
    @classmethod
    def validate_starts_at_future(cls, v: datetime) -> datetime:
        """
        Validate that event starts in the future.
        """
        # Make timezone-aware if naive
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        
        now = datetime.now(timezone.utc)
        if v <= now:
            raise ValueError("Event start time must be in the future")
        return v


class EventResponse(BaseModel):
    """Response schema for event data."""
    
    id: int
    event_code: str
    name: str
    venue: str
    category: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    starts_at: datetime
    ticket_price: int
    seats_available: int
    created_at: datetime
    
    class Config:
        from_attributes = True
