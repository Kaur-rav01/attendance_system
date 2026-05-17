"""encryption.py — AES-256-GCM encryption for face vectors."""

import base64
import os
import struct
import numpy as np
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

settings = get_settings()


def _get_key() -> bytes:
    key = settings.encryption_key
    if key:
        raw = base64.b64decode(key)
        return raw[:32].ljust(32, b'\x00')
    # Fallback: derive from secret_key (not production-safe)
    sk = settings.secret_key.encode()
    return (sk * 4)[:32]


def encrypt_bytes(data: bytes) -> bytes:
    key = _get_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ct = aesgcm.encrypt(nonce, data, None)
    return nonce + ct


def decrypt_bytes(blob: bytes) -> bytes:
    key = _get_key()
    aesgcm = AESGCM(key)
    nonce, ct = blob[:12], blob[12:]
    return aesgcm.decrypt(nonce, ct, None)


def encrypt_float_array(arr: np.ndarray) -> bytes:
    raw = struct.pack(f"{len(arr)}f", *arr.tolist())
    return encrypt_bytes(raw)


def decrypt_float_array(blob: bytes, dim: int) -> np.ndarray:
    raw = decrypt_bytes(blob)
    vals = struct.unpack(f"{dim}f", raw)
    return np.array(vals, dtype=np.float32)
