"""Security utilities for password hashing."""

import bcrypt


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using a salted bcrypt digest."""
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")
