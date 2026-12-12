"""
API Routers (HTTP Layer)

FastAPI routers for auth, events, bookings, tickets.
"""
from app.routers.auth import router as auth_router

__all__ = ["auth_router"]
