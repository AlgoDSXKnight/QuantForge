import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.api.routes.analytics import router as analytics_router
from app.api.routes.backtest import router as backtest_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.health import router as health_router
from app.api.routes.holding import router as holding_router
from app.api.routes.market_data import router as market_data_router
from app.api.routes.ml import router as ml_router
from app.api.routes.portfolio import router as portfolio_router
from app.api.routes.summary import router as summary_router
from app.api.routes.transaction import router as transaction_router
from app.api.routes.upstox import router as upstox_router
from app.api.routes.user import router as user_router
from app.api.routes.watchlist import router as watchlist_router
from app.core.config import settings
from app.core.exceptions import QuantForgeException
from app.core.logging_config import configure_logging
from app.market_data.websocket.stream_router import ws_router

configure_logging(settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "message": "QuantForge API is running!",
        "version": settings.API_VERSION,
    }


@app.exception_handler(QuantForgeException)
async def quantforge_exception_handler(
    request: Request,
    exc: QuantForgeException,
):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.message},
    )


@app.exception_handler(IntegrityError)
async def integrity_error_handler(
    request: Request,
    exc: IntegrityError,
):
    logger.warning("Database integrity conflict on %s", request.url.path)
    return JSONResponse(
        status_code=409,
        content={"error": "Resource conflict or duplicate record."},
    )


@app.exception_handler(ValueError)
async def value_error_handler(
    request: Request,
    exc: ValueError,
):
    return JSONResponse(
        status_code=400,
        content={"error": str(exc)},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
):
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error."},
    )


app.include_router(health_router)
app.include_router(user_router)
app.include_router(portfolio_router)
app.include_router(transaction_router)
app.include_router(holding_router)
app.include_router(dashboard_router)
app.include_router(summary_router)
app.include_router(upstox_router)
app.include_router(watchlist_router)
app.include_router(market_data_router)
app.include_router(analytics_router)
app.include_router(backtest_router)
app.include_router(ml_router)
app.include_router(ws_router)
