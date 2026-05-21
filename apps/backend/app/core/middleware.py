"""Security-Middlewares — Headers + Body-Size."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Setzt eine Reihe von Defense-in-Depth-Headers.

    - HSTS: HTTPS-Only (browser cached für 6 Monate).
    - X-Frame-Options: Clickjacking-Schutz für eventuelle iframes.
    - X-Content-Type-Options: kein MIME-Sniffing.
    - Referrer-Policy: keine cross-origin referrer.
    - Permissions-Policy: standardmäßig keine Sensoren / Geolocation.
    """

    def __init__(self, app: ASGIApp, enable_hsts: bool = True):
        super().__init__(app)
        self.enable_hsts = enable_hsts

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        if self.enable_hsts:
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=15552000; includeSubDomains",
            )
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "geolocation=(), microphone=(), camera=(), interest-cohort=()",
        )
        return response


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Lehnt Requests mit zu großem Body früh ab (Content-Length-basiert).

    Verteidigung gegen Memory-Exhaustion und Storage-Bloat. Streams ohne
    Content-Length werden nicht hier, sondern beim ersten read() vom
    Endpoint blockiert (Pydantic schmeißt 422 sobald Felder über ihre
    max_length kommen).
    """

    def __init__(self, app: ASGIApp, max_bytes: int = 5 * 1024 * 1024):
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next):
        cl = request.headers.get("content-length")
        if cl is not None:
            try:
                if int(cl) > self.max_bytes:
                    return JSONResponse(
                        status_code=413,
                        content={
                            "detail": (
                                f"Request-Body über {self.max_bytes // 1024} KB "
                                "ist nicht erlaubt."
                            )
                        },
                    )
            except ValueError:
                pass
        return await call_next(request)
