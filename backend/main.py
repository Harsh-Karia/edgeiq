"""EdgeIQ — FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from kalshi.client import kalshi_client
from scheduler import start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    # Startup
    logger.info("EdgeIQ starting up...")
    await init_db()
    logger.info("Database tables created")

    # Load Kalshi RSA key
    try:
        kalshi_client.init()
        logger.info("Kalshi RSA key loaded")
    except Exception:
        logger.warning("Kalshi key not configured — some features will be unavailable")

    # Start background jobs
    start_scheduler()

    yield

    # Shutdown
    from scheduler import scheduler
    scheduler.shutdown(wait=False)
    logger.info("EdgeIQ shut down")


app = FastAPI(
    title="EdgeIQ",
    description="AI-powered sports prediction market edge finder",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
from routers.alerts import router as alerts_router
from routers.auth import router as auth_router
from routers.backtest import router as backtest_router
from routers.markets import router as markets_router
from routers.positions import router as positions_router
from routers.settings import router as settings_router

app.include_router(auth_router)
app.include_router(markets_router)
app.include_router(positions_router)
app.include_router(alerts_router)
app.include_router(settings_router)
app.include_router(backtest_router)


@app.get("/")
async def root():
    return {"name": "EdgeIQ", "status": "running", "version": "0.1.0"}


@app.get("/health")
async def health():
    return {"status": "ok"}


# ── Manual trigger endpoints (useful during hackathon) ──────────────


@app.post("/trigger/scan")
async def trigger_scan():
    """Manually trigger a signal scan (for demo/testing)."""
    from scheduler import scan_for_signals
    await scan_for_signals()
    return {"status": "scan complete"}


@app.post("/trigger/refresh")
async def trigger_refresh():
    """Manually trigger a market price refresh."""
    from scheduler import refresh_prices
    await refresh_prices()
    return {"status": "refresh complete"}


@app.post("/trigger/analyze/{market_id}")
async def trigger_analyze(market_id: str):
    """Manually run the full pipeline on a single market."""
    from pipeline import run_full_pipeline

    try:
        raw = await kalshi_client.get_market(market_id)
        from kalshi.parser import parse_market
        market = parse_market(raw)
        result = await run_full_pipeline(market)
        return result
    except Exception as e:
        return {"error": str(e)}
