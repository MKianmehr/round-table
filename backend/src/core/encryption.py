"""Column-level encryption for sensitive data (e.g. API keys) at rest.

Uses Fernet (AES-128-CBC + HMAC-SHA256) wrapped in MultiFernet so keys can be
rotated without downtime: add the new key at position 0, redeploy, re-encrypt
rows lazily or with a migration, then drop the retired key.

Keys are loaded from SECURITY_ENCRYPTION_KEYS (comma-separated). The first key
encrypts new writes; every key is tried on read.
"""

from functools import lru_cache
from typing import Any

from cryptography.fernet import Fernet, MultiFernet
from sqlalchemy import LargeBinary
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

from src.core.config import get_settings


@lru_cache(maxsize=1)
def _get_cipher() -> MultiFernet:
    keys = get_settings().security.encryption_key_list
    if not keys:
        raise RuntimeError(
            "SECURITY_ENCRYPTION_KEYS is not configured. Generate a key with: "
            "python -c 'from cryptography.fernet import Fernet; "
            "print(Fernet.generate_key().decode())'"
        )
    return MultiFernet([Fernet(k.encode()) for k in keys])


def encrypt_str(value: str) -> bytes:
    return _get_cipher().encrypt(value.encode())


def decrypt_bytes(value: bytes) -> str:
    return _get_cipher().decrypt(value).decode()


class EncryptedString(TypeDecorator[str]):
    """SQLAlchemy column type that transparently encrypts strings at rest."""

    impl = LargeBinary
    cache_ok = True

    def process_bind_param(
        self,
        value: str | None,
        dialect: Dialect,  # pyright: ignore[reportUnusedParameter]
    ) -> bytes | None:
        if value is None:
            return None
        return encrypt_str(value)

    def process_result_value(
        self,
        value: Any,
        dialect: Dialect,  # pyright: ignore[reportUnusedParameter]
    ) -> str | None:
        if value is None:
            return None
        return decrypt_bytes(bytes(value))
