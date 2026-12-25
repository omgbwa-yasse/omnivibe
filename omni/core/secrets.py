"""Encryption of secrets kept in the database (connector credentials, API keys).

Fernet (AES-128-CBC + HMAC-SHA256). The key comes from OMNI_SECRETS_KEY (a Fernet key, see
`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`).
Without it, a key is derived from SECRET_KEY so development works; production must set it,
and rotating SECRET_KEY then no longer breaks stored secrets.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


class SecretsError(Exception):
    pass


def _fernet() -> Fernet:
    key = os.environ.get("OMNI_SECRETS_KEY")
    if not key:
        key = base64.urlsafe_b64encode(hashlib.sha256(f"omni-secrets:{settings.SECRET_KEY}".encode()).digest()).decode()
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_json(data: dict) -> str:
    return _fernet().encrypt(json.dumps(data, separators=(",", ":")).encode()).decode() if data else ""


def decrypt_json(token: str) -> dict:
    if not token:
        return {}
    try:
        return json.loads(_fernet().decrypt(token.encode()))
    except InvalidToken as e:
        raise SecretsError("Stored secrets cannot be decrypted (OMNI_SECRETS_KEY changed?).") from e
