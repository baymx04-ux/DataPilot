"""Unit tests for password hashing and token security."""

from app.core.security import verify_password, get_password_hash


def test_password_hashing():
    """get_password_hash produces a bcrypt hash that verify_password accepts."""
    password = "securePass123"
    hashed = get_password_hash(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_password_hash_is_different_each_time():
    """Bcrypt includes a salt, so hashing the same password twice differs."""
    password = "securePass123"
    hash1 = get_password_hash(password)
    hash2 = get_password_hash(password)
    assert hash1 != hash2
