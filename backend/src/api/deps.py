"""Shared API-level dependencies.

Re-exports commonly used dependencies so routers can import from one place.
"""

from src.auth.dependencies import get_current_user, require_admin
from src.core.dependencies import CurrentSession, TransactionSession, get_db

__all__ = [
    "CurrentSession",
    "TransactionSession",
    "get_current_user",
    "get_db",
    "require_admin",
]
