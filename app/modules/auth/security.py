"""Password, bearer token, and one-time-code primitives using the standard library."""

import base64
import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta

from app.core.config import Settings
from app.core.exceptions import AuthenticationError

_PASSWORD_ROUNDS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PASSWORD_ROUNDS)
    return f"pbkdf2-sha256${_PASSWORD_ROUNDS}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, rounds_text, salt_text, digest_text = encoded.split("$", 3)
        if scheme != "pbkdf2-sha256":
            return False
        rounds = int(rounds_text)
        if rounds < 600_000:
            return False
        expected = _unb64(digest_text)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), _unb64(salt_text), rounds)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: int, role: str, settings: Settings) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_minutes)).timestamp()),
        "type": "access",
    }
    header = _b64(b'{"alg":"HS256","typ":"JWT"}')
    signing_input = f"{header}.{_b64(json.dumps(payload, separators=(',', ':')).encode())}"
    return f"{signing_input}.{_signature(signing_input, _secret(settings))}"


def verify_access_token(token: str, settings: Settings) -> dict[str, str | int]:
    try:
        head, body, signature = token.split(".", 2)
        signing_input = f"{head}.{body}"
        if not hmac.compare_digest(signature, _signature(signing_input, _secret(settings))):
            raise ValueError
        header = json.loads(_unb64(head))
        claims = json.loads(_unb64(body))
        if header != {"alg": "HS256", "typ": "JWT"} or claims["type"] != "access":
            raise ValueError
        if not isinstance(claims["sub"], str) or int(claims["exp"]) <= int(
            datetime.now(UTC).timestamp()
        ):
            raise ValueError
        return claims
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        raise AuthenticationError("The access token is invalid or expired.") from None


def opaque_token() -> str:
    return secrets.token_urlsafe(48)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def otp_digest(mobile: str, code: str, settings: Settings) -> str:
    return hmac.new(_secret(settings), f"{mobile}:{code}".encode(), hashlib.sha256).hexdigest()


def new_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def identifier_digest(value: str) -> str:
    return hashlib.sha256(value.strip().casefold().encode()).hexdigest()


def _secret(settings: Settings) -> bytes:
    if settings.auth_token_secret is None:
        raise RuntimeError("AUTH_TOKEN_SECRET is required for authentication")
    return settings.auth_token_secret.get_secret_value().encode()


def _signature(value: str, secret: bytes) -> str:
    return _b64(hmac.new(secret, value.encode(), hashlib.sha256).digest())


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
