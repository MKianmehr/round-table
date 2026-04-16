import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from src import models as _models  # noqa: F401  # populate mapper registry
from src.api.v1.router import api_v1_router
from src.chat.checkpointer import close_checkpointer
from src.core.cache import close_redis
from src.core.config import get_settings
from src.core.exceptions import AppError, app_exception_handler
from src.core.middleware import RequestIdMiddleware, RequestTimingMiddleware

settings = get_settings()

logging.basicConfig(
    level=logging.DEBUG if settings.app.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Startup and shutdown events."""
    yield
    await close_checkpointer()
    await close_redis()


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.app.APP_NAME,
        version=settings.app.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # Middleware (order matters — outermost first)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.app.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(RequestTimingMiddleware)
    application.add_middleware(RequestIdMiddleware)

    # Exception handlers
    application.add_exception_handler(AppError, app_exception_handler)

    # Routers
    application.include_router(api_v1_router)

    # Health check
    @application.get("/health", tags=["Health"])
    async def health():
        return {"status": "ok"}

    return application


app = create_app()
