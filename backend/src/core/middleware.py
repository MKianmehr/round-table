import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from src.core.security import decode_token

logger = logging.getLogger(__name__)


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attach a unique request ID to every request/response."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class RequestTimingMiddleware(BaseHTTPMiddleware):
    """Log request method, path, status, and duration."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "%s %s → %s (%.1fms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response


class UserIdMiddleware(BaseHTTPMiddleware):
    """Populate `request.state.user_id` + `request.state.claims` from a Bearer JWT.

    Hot-path routes (chat streaming) read `request.state.user_id` directly with
    zero DB roundtrip. CRUD routes continue to use `Depends(get_current_user)`
    for the DB-backed `is_active` enforcement.

    Failures leave the state unset. Downstream `Depends(get_current_user)` will
    still 401 if a protected route needs a verified user.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        auth = request.headers.get("authorization") or ""
        if auth.lower().startswith("bearer "):
            token = auth.split(None, 1)[1].strip()
            payload = decode_token(token)
            if payload and payload.get("type") == "access":
                sub = payload.get("sub")
                if sub:
                    try:
                        request.state.user_id = uuid.UUID(str(sub))
                        request.state.claims = payload
                    except ValueError:
                        # Malformed sub; leave state unset.
                        pass
        return await call_next(request)
