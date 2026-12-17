import logging
from typing import Any

import socketio

from app.core.security import get_socket_current_user

logger = logging.getLogger(__name__)

# CORS is handled by FastAPI's CORSMiddleware on the outer ASGI app.
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=[],
    always_connect=True,
)


def get_user_from_socket_cookies(environ: dict[str, Any]) -> str | None:
    """Extract and verify user ID from Socket.IO handshake cookies."""
    try:
        cookie_header = environ.get("HTTP_COOKIE", "")
        if not cookie_header:
            return None

        cookies: dict[str, str] = {}
        for cookie in cookie_header.split("; "):
            if "=" in cookie:
                key, value = cookie.split("=", 1)
                cookies[key] = value

        access_token = cookies.get("access_token")
        if not access_token:
            return None

        return get_socket_current_user(access_token)
    except Exception as exc:
        logger.error("Error extracting user from socket cookies: %s", exc)
        return None
