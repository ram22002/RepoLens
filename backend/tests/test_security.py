import pytest

from app.security import (
    create_oauth_state,
    create_session_token,
    decrypt_token,
    encrypt_token,
    verify_oauth_state,
    verify_session_token,
)


def test_token_encryption_roundtrip():
    secret = "gho_superSecretToken12345"
    encrypted = encrypt_token(secret)
    assert encrypted != secret
    assert decrypt_token(encrypted) == secret


def test_token_decryption_rejects_tampered_data():
    with pytest.raises(ValueError):
        decrypt_token("not-valid-ciphertext")


def test_session_token_roundtrip_and_tamper():
    token = create_session_token(42)
    assert verify_session_token(token) == 42
    assert verify_session_token(token + "tamper") is None


def test_oauth_state_roundtrip_and_tamper():
    state = create_oauth_state()
    assert verify_oauth_state(state) is True
    assert verify_oauth_state("invalid.state") is False
