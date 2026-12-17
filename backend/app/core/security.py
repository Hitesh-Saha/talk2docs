from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Cookie, Header, HTTPException
from jose import JWTError, jwt

from app.core.config import settings

JWT_SECRET = settings.SECRET_KEY
JWT_ALGORITHM = settings.ALGORITHM
JWT_EXPIRATION_HOURS = settings.ACCESS_TOKEN_EXPIRE_MINUTES / 60


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def create_jwt_token(user_id: str, email: str) -> str:
    """Create a signed JWT token for an authenticated user."""
    expiration = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    payload = {
        "user_id": user_id,
        "email": email,
        "exp": expiration,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_jwt_token(token: str) -> str:
    """Decode and validate a JWT token, returning the `user_id`."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_user(
    authorization: str | None = Header(None),
    access_token: str | None = Cookie(None),
) -> str:
    """FastAPI dependency resolving the authenticated user ID from header or cookie."""
    token: str | None = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]
    elif access_token:
        token = access_token

    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return decode_jwt_token(token)


def get_socket_current_user(token: str) -> str:
    """Resolve user ID from a Socket.IO cookie token."""
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return decode_jwt_token(token)
