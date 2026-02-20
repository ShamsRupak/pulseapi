import uuid

import pytest
from jose import JWTError

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    def test_hash_password_returns_hash(self):
        hashed = hash_password("mysecretpassword")
        assert hashed != "mysecretpassword"
        assert hashed.startswith("$2b$")

    def test_verify_password_correct(self):
        hashed = hash_password("mysecretpassword")
        assert verify_password("mysecretpassword", hashed) is True

    def test_verify_password_incorrect(self):
        hashed = hash_password("mysecretpassword")
        assert verify_password("wrongpassword", hashed) is False

    def test_hash_password_unique_salts(self):
        hash1 = hash_password("samepassword")
        hash2 = hash_password("samepassword")
        assert hash1 != hash2


class TestJWTTokens:
    def test_create_access_token(self):
        user_id = str(uuid.uuid4())
        token = create_access_token(subject=user_id)
        assert isinstance(token, str)
        assert len(token) > 0

    def test_decode_access_token(self):
        user_id = str(uuid.uuid4())
        token = create_access_token(subject=user_id, extra_claims={"role": "user"})
        payload = decode_token(token)
        assert payload["sub"] == user_id
        assert payload["type"] == "access"
        assert payload["role"] == "user"
        assert "exp" in payload
        assert "jti" in payload

    def test_create_refresh_token(self):
        user_id = str(uuid.uuid4())
        token = create_refresh_token(subject=user_id)
        payload = decode_token(token)
        assert payload["sub"] == user_id
        assert payload["type"] == "refresh"

    def test_decode_invalid_token_raises(self):
        with pytest.raises(JWTError):
            decode_token("invalid.token.here")

    def test_token_contains_jti(self):
        token = create_access_token(subject="test")
        payload = decode_token(token)
        assert "jti" in payload
        # JTI should be a valid UUID
        uuid.UUID(payload["jti"])

    def test_access_and_refresh_tokens_differ(self):
        user_id = str(uuid.uuid4())
        access = create_access_token(subject=user_id)
        refresh = create_refresh_token(subject=user_id)
        assert access != refresh
