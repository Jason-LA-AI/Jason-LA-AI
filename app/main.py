"""FastAPI application entry point."""

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.dashboard import STATIC_DIRECTORY, router as dashboard_router
from app.api.replies import router as reply_router
from app.api.router import api_router
from app.config.settings import settings
from app.discovery import DOCUMENTS, record_read
from app.ride_guides import GUIDES


PUBLIC_CANONICAL_PATHS = frozenset(
    {
        *GUIDES,
        "/areas",
        "/contact",
        "/gallery",
        "/ont-airport-transportation",
        "/private-car-service",
        "/quote",
        "/services",
        "/stories",
        "/student-airport-pickup",
        "/vehicle",
    }
)


def create_application() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
    )
    application.include_router(api_router, prefix=settings.api_prefix)
    application.include_router(dashboard_router)
    application.include_router(reply_router)
    if settings.is_production:
        application.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.trusted_hosts,
        )

    @application.middleware("http")
    async def production_security_headers(request: Request, call_next):
        canonical_path = request.url.path.rstrip("/")
        if request.url.path.endswith("/") and canonical_path in PUBLIC_CANONICAL_PATHS:
            destination = f"{settings.site_url.rstrip('/')}{canonical_path}"
            if request.url.query:
                destination = f"{destination}?{request.url.query}"
            response = RedirectResponse(url=destination, status_code=308)
        else:
            response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if settings.is_production:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
            response.headers.setdefault(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                "script-src 'self' 'unsafe-inline'; connect-src 'self'; base-uri 'self'; "
                "form-action 'self'; frame-ancestors 'none'",
            )
        if request.url.path in {"/", "/contact"}:
            # A private response may contain a coarse attribution label from this request.
            response.headers.setdefault("Cache-Control", "private, no-cache")
        if (request.method == "GET"
                and (request.url.path in PUBLIC_CANONICAL_PATHS
                     or request.url.path == "/" or request.url.path in DOCUMENTS)
                and not (request.url.path == "/contact" and request.query_params.get("reply") == "received")):
            record_read(request, response.status_code)
        return response
    application.mount(
        "/static",
        StaticFiles(directory=str(STATIC_DIRECTORY)),
        name="static",
    )
    return application


app = create_application()
