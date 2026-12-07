"""
main.py - FastAPI application entry point for Hawkeye SOC Analyzer.

Run with:
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
"""
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import init_db
from backend.api.routes_logs     import router as logs_router
from backend.api.routes_alerts   import router as alerts_router
from backend.api.routes_reports  import router as reports_router
from backend.utils.logger import get_logger

logger = get_logger(__name__)

# Comma-separated origins, e.g. "http://localhost:8501,http://127.0.0.1:8501"
# Set CORS_ALLOW_ORIGINS="*" only if you intentionally want a wide-open wildcard.
_raw_origins = os.getenv("CORS_ALLOW_ORIGINS", "http://localhost:8501")
ALLOWED_ORIGINS = [origin.strip() for origin in _raw_origins.split(",") if origin.strip()]


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    init_db()
    logger.info("Hawkeye SOC Analyzer API started. DB initialised.")
    yield
    logger.info("Hawkeye SOC Analyzer API shutting down.")


# ── App Initialisation ────────────────────────────────────────────────────────

app = FastAPI(
    title       = "Hawkeye SOC Analyzer API",
    description = "AI-powered Security Operations Center log analysis tool.",
    version     = "1.0.0",
    docs_url    = "/docs",
    redoc_url   = "/redoc",
    lifespan    = lifespan,
)

# Allow the Streamlit dashboard (or configured frontend origins) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ALLOWED_ORIGINS or ["http://localhost:8501"],
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(logs_router)
app.include_router(alerts_router)
app.include_router(reports_router)


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "service": "hawkeye-soc-analyzer"}


@app.get("/", tags=["Health"])
def root():
    return {
        "message": "Hawkeye SOC Analyzer API",
        "docs":    "/docs",
        "redoc":   "/redoc",
    }