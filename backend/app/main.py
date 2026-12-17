from contextlib import asynccontextmanager
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.api import analytics, analytics_entries, auth, management, qr_scan
from app.core.database import engine
from visitor_passes_module import ensure_visitor_passes_table, router as visitor_passes_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_visitor_passes_table()
    yield


app = FastAPI(
    title="ZSecurity API",
    description="Society Vehicle Identity and Security Verification System",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.state.limiter = auth.limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.include_router(auth.router)
app.include_router(management.router)
app.include_router(qr_scan.router)
app.include_router(visitor_passes_router)
app.include_router(analytics.router)
app.include_router(analytics_entries.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to ZSecurity API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            database_name = connection.execute(
                text("SELECT DATABASE()")
            ).scalar()

            server_version = connection.execute(
                text("SELECT VERSION()")
            ).scalar()

        return {
            "status": "healthy",
            "application": "ZSecurity API",
            "database": "connected",
            "database_name": database_name,
            "database_server_version": server_version,
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable",
        )
