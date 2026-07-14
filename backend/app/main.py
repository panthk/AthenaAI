"""FastAPI application entrypoint."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router as research_router
from .config import get_settings

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create tables on startup when running against a dev database."""
    settings = get_settings()
    if settings.auto_create_tables:
        # Imported lazily so importing the app never requires a live DB driver
        # unless auto-creation is actually enabled.
        from .db.session import create_all

        try:
            await create_all()
        except Exception:  # noqa: BLE001 - don't block startup if DB is absent in dev
            logging.getLogger("athena").warning(
                "auto_create_tables is on but the database was unreachable; "
                "continuing without it."
            )
    yield


app = FastAPI(title="Athena AI", version="0.1.0", lifespan=lifespan)

# Allow the Next.js frontend (a different origin) to call the API from a browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_allow_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(research_router)


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok"}
