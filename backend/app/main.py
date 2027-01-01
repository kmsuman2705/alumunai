import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect, text

from . import models  # noqa: F401  (registers tables)
from .bootstrap import run as run_bootstrap
from .config import get_settings
from .database import Base, SessionLocal, engine
from .routers import (admin, alumni, auth, content, events, headmasters, locations, media, needs, offerings,
                      registrations, schools)
from .seed import run as run_seed

settings = get_settings()


class JsonFormatter(logging.Formatter):
    _skip = set(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {"message", "asctime"}

    def format(self, record):
        data = {"time": self.formatTime(record), "level": record.levelname, "logger": record.name,
                "message": record.getMessage()}
        data.update({k: v for k, v in record.__dict__.items() if k not in self._skip})
        if record.exc_info:
            data["exception"] = self.formatException(record.exc_info)
        return json.dumps(data, default=str)


_handler = logging.StreamHandler()
_handler.setFormatter(JsonFormatter())
logging.basicConfig(level=logging.INFO, handlers=[_handler], force=True)
logger = logging.getLogger("app")


def _add_missing_columns() -> None:
    """create_all() never alters existing tables; add columns introduced after a database was first created."""
    added = {
        # existing schools stay visible: they default to APPROVED
        "schools": {"headmaster_photo_url": "VARCHAR(500)", "status": "VARCHAR(20) NOT NULL DEFAULT 'APPROVED'",
                    "rejection_reason": "VARCHAR(500)", "created_by": "INTEGER"},
        "alumni_profiles": {"contact_email": "VARCHAR(254)", "connect_reason": "TEXT"},
        "users": {"joining_date": "DATE", "service_date": "DATE"},
        "donors": {"need_id": "INTEGER", "support_type": "VARCHAR(100)", "amount": "FLOAT",
                   "donor_contact": "VARCHAR(200)", "created_at": "TIMESTAMP"},
    }
    insp = inspect(engine)
    with engine.begin() as conn:
        for table, cols in added.items():
            existing = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in cols.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    _add_missing_columns()
    with SessionLocal() as db:
        run_seed(db)
    run_bootstrap()
    yield


app = FastAPI(
    title="Dr. B R Ambedkat Konaseema Rural Schools Alumni Portal", version="1.0.0", lifespan=lifespan,
    docs_url="/api/docs" if settings.is_local else None,
    redoc_url=None,
    openapi_url="/api/openapi.json" if settings.is_local else None,
)

app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    if not settings.is_local:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    logger.error("Unhandled error", exc_info=exc, extra={"path": request.url.path})
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


for r in (auth.router, locations.router, schools.router, content.staff_router, content.facility_router,
          content.news_router, content.donor_router, events.router, alumni.router, registrations.router,
          headmasters.router, admin.router, media.router, needs.router, offerings.router):
    app.include_router(r, prefix="/api")


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok"}
