import hashlib
import hmac
import secrets
from typing import Optional
from uuid import UUID


def generate_api_key(key_id: UUID, pepper: str) -> tuple[str, str, str]:
    token = secrets.token_urlsafe(32)
    salt = secrets.token_urlsafe(16)
    hashed = hash_api_key(token=token, salt=salt, pepper=pepper)
    raw_key = f"rs_{key_id}.{token}"
    return raw_key, hashed, salt


def parse_raw_key(raw_key: str) -> Optional[tuple[UUID, str]]:
    if not raw_key or not raw_key.startswith("rs_"):
        return None
    try:
        prefix, token = raw_key.split(".", 1)
        key_id = UUID(prefix.replace("rs_", ""))
    except (ValueError, AttributeError):
        return None
    if not token:
        return None
    return key_id, token


def hash_api_key(token: str, salt: str, pepper: str) -> str:
    digest = hashlib.sha256(f"{token}:{salt}:{pepper}".encode("utf-8")).hexdigest()
    return digest


def verify_api_key(token: str, salt: str, pepper: str, expected_hash: str) -> bool:
    actual = hash_api_key(token=token, salt=salt, pepper=pepper)
    return hmac.compare_digest(actual, expected_hash)
