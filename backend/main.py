"""FastAPI application entry point with security headers and environment-aware docs."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from backend.routes import router
from database.session import SessionLocal, init_db
from intelligence.rag.readiness import validate_retrieval


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables on startup."""
    init_db()
    _app.state.retrieval_started = False
    if os.getenv("AEGIS_ENFORCE_READINESS") == "1":
        try:
            configuration = validate_retrieval(warm=True)
            logging.getLogger(__name__).info("Retrieval startup configuration %s", configuration)
            _app.state.retrieval_started = True
        except Exception:
            logging.getLogger(__name__).exception("Retrieval startup validation failed.")
    yield


_is_prod = os.getenv("ENV", "development").lower() == "production"

app = FastAPI(
    title="AI-Driven Cloud Security Intelligence & Governance API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    openapi_url=None if _is_prod else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Attach baseline HTTP security headers."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


app.include_router(router)


@app.get("/ready")
def ready(request: Request):
    try:
        if os.getenv("AEGIS_ENFORCE_READINESS") == "1" and not request.app.state.retrieval_started:
            raise RuntimeError("Startup validation did not complete.")
        configuration = validate_retrieval()
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - any dependency failure makes the service unready.
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return {"status": "ready", **configuration}
