from __future__ import annotations

import base64
import hashlib
import json
import os
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .exceptions import VaultAuthError, VaultIntegrityError


def _b64e(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def _b64d(value: str) -> bytes:
    try:
        return base64.b64decode(value.encode("ascii"), validate=True)
    except Exception as exc:  # pragma: no cover - defensive
        raise VaultIntegrityError("Invalid base64 payload") from exc


def derive_key(master_password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(
        master_password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
        dklen=32,
    )


def encrypt_payload(payload: dict[str, Any], master_password: str) -> dict[str, Any]:
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = derive_key(master_password, salt)

    plaintext = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)

    return {
        "format": "vaultforge-v1",
        "kdf": "scrypt",
        "cipher": "aes-256-gcm",
        "salt": _b64e(salt),
        "nonce": _b64e(nonce),
        "ciphertext": _b64e(ciphertext),
    }


def decrypt_payload(blob: dict[str, Any], master_password: str) -> dict[str, Any]:
    required_keys = {"format", "salt", "nonce", "ciphertext"}
    if not required_keys.issubset(set(blob.keys())):
        raise VaultIntegrityError("Vault blob missing required fields")

    if blob.get("format") != "vaultforge-v1":
        raise VaultIntegrityError("Unsupported vault format")

    salt = _b64d(blob["salt"])
    nonce = _b64d(blob["nonce"])
    ciphertext = _b64d(blob["ciphertext"])

    key = derive_key(master_password, salt)
    try:
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, None)
    except InvalidTag as exc:
        raise VaultAuthError("Failed to unlock vault. Wrong master password?") from exc
    except Exception as exc:  # pragma: no cover - defensive
        raise VaultIntegrityError("Vault decryption failed") from exc

    try:
        decoded = json.loads(plaintext.decode("utf-8"))
    except Exception as exc:
        raise VaultIntegrityError("Decrypted data is invalid JSON") from exc

    if not isinstance(decoded, dict):
        raise VaultIntegrityError("Decrypted payload must be an object")

    return decoded
