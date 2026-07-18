from __future__ import annotations

import hashlib
import hmac


def hash_token(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def verify_token(supplied: str, expected_hash: str) -> bool:
    return hmac.compare_digest(hash_token(supplied), expected_hash)
