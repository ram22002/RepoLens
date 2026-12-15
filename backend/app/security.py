import base64
import hashlib
import hmac
import json
import secrets
import time
from nacl.exceptions import CryptoError
from nacl.secret import SecretBox

from app.config import get_settings

SESSION_COOKIE_NAME = "repolens_session"
SESSION_MAX_AGE_SECONDS = 60 * 60 * 24 * 7  # 7 days
OAUTH_STATE_MAX_AGE_SECONDS = 600  # 10 minutes


def _get_secret_box() -> SecretBox:
    settings = get_settings()
    raw = settings.token_encryption_key or settings.secret_key
    key = hashlib.sha256(raw.encode("utf-8")).digest()
    return SecretBox(key)


def encrypt_token(plain_token: str) -> str:
    encrypted = _get_secret_box().encrypt(plain_token.encode("utf-8"))
    return base64.urlsafe_b64encode(encrypted).decode("ascii")


def decrypt_token(encrypted_token: str) -> str:
    try:
        raw = base64.urlsafe_b64decode(encrypted_token.encode("ascii"))
        return _get_secret_box().decrypt(raw).decode("utf-8")
    except (CryptoError, ValueError) as exc:
        raise ValueError("Unable to decrypt stored GitHub token") from exc


def _sign_payload(payload: dict, purpose: str) -> str:
    key = hashlib.sha256(f"{get_settings().secret_key}:{purpose}".encode("utf-8")).digest()
    body = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).decode("ascii")
    sig = hmac.new(key, body.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def _verify_payload(token: str, purpose: str, max_age_seconds: int) -> dict | None:
    try:
        body, sig = token.split(".", 1)
        key = hashlib.sha256(f"{get_settings().secret_key}:{purpose}".encode("utf-8")).digest()
        expected = hmac.new(key, body.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(body.encode("ascii")).decode("utf-8"))
        exp = payload.get("exp")
        if not isinstance(exp, (int, float)) or time.time() > exp:
            return None
        return payload
    except (ValueError, json.JSONDecodeError, TypeError):
        return None


def create_session_token(user_id: int) -> str:
    return _sign_payload({"uid": user_id, "exp": int(time.time()) + SESSION_MAX_AGE_SECONDS}, "session")


def verify_session_token(token: str) -> int | None:
    payload = _verify_payload(token, "session", SESSION_MAX_AGE_SECONDS)
    if not payload or "uid" not in payload:
        return None
    try:
        return int(payload["uid"])
    except (ValueError, TypeError):
        return None


def create_oauth_state() -> str:
    return _sign_payload(
        {"nonce": secrets.token_urlsafe(16), "exp": int(time.time()) + OAUTH_STATE_MAX_AGE_SECONDS},
        "oauth-state",
    )


def verify_oauth_state(state: str) -> bool:
    return _verify_payload(state, "oauth-state", OAUTH_STATE_MAX_AGE_SECONDS) is not None
