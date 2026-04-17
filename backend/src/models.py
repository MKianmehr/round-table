"""Aggregator that imports every ORM model.

Import this module (anywhere that needs the full mapper registry populated —
app startup, Alembic env, tests) so that string-based relationship targets
resolve regardless of which domain module is touched first.
"""

from src.assistants.models import Assistant
from src.auth.models import RefreshToken
from src.chat.models import ChatMessage, ChatThread, MessageRole
from src.llm.models import LLMCredential, LLMProvider
from src.users.models import User

__all__ = [
    "Assistant",
    "ChatMessage",
    "ChatThread",
    "LLMCredential",
    "LLMProvider",
    "MessageRole",
    "RefreshToken",
    "User",
]
