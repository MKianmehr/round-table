import logging

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from src import models as _models  # noqa: F401  # populate mapper registry
from src.api.v1.router import api_v1_router
from src.core.config import get_settings
from src.core.exceptions import AppError, app_exception_handler
from src.core.lifespan import lifespan
from src.core.middleware import (
    RequestIdMiddleware,
    RequestTimingMiddleware,
    UserIdMiddleware,
)

settings = get_settings()

logging.basicConfig(
    level=logging.DEBUG if settings.app.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.app.APP_NAME,
        version=settings.app.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # Middleware (order matters — outermost first).
    # CORS must be outermost to handle preflights before anything else.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.app.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(RequestTimingMiddleware)
    application.add_middleware(RequestIdMiddleware)
    # UserIdMiddleware: populates request.state.user_id from Bearer JWT.
    # Hot-path streaming uses it; CRUD routes still use Depends(get_current_user)
    # for the DB-backed is_active check.
    application.add_middleware(UserIdMiddleware)

    # Exception handlers
    application.add_exception_handler(AppError, app_exception_handler)

    # Routers
    application.include_router(api_v1_router)

    # Health check (does not depend on resources — useful pre-startup probe)
    @application.get("/health", tags=["Health"])
    async def health():
        return {"status": "ok"}

    return application


app = create_app()
