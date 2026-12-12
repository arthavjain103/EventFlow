"""
Data Access Layer (Repositories)

Abstract database operations, build queries, return domain objects.
"""
from app.repositories.user_repository import UserRepository

__all__ = ["UserRepository"]
