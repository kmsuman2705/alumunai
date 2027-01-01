"""Idempotent production bootstrap on container startup.

When ENVIRONMENT=production and ADMIN_EMAIL + ADMIN_PASSWORD are configured,
creates the first administrator if none exists yet (so `docker compose build &&
docker compose up -d` gives a working login immediately with no extra commands).
Locations are always seeded. Existing admins are never modified, so changing a
password in the UI is preserved across restarts.
"""
import logging

from sqlalchemy import select

from .config import get_settings
from .database import SessionLocal
from .models import RegStatus, Role, User
from .schemas import _check_password
from .security import hash_password
from .seed import seed_locations

logger = logging.getLogger("bootstrap")
settings = get_settings()


def run() -> None:
    with SessionLocal() as db:
        seed_locations(db)
        if settings.is_local or not settings.admin_email or not settings.admin_password:
            return
        existing = db.scalar(select(User).where(User.role == Role.ADMIN.value))
        if existing:
            return
        try:
            _check_password(settings.admin_password)
        except ValueError as exc:
            logger.warning("ADMIN_PASSWORD rejected: %s", exc)
            return
        email = settings.admin_email.lower().strip()
        if db.scalar(select(User).where(User.email == email)):
            logger.warning("ADMIN_EMAIL already belongs to another account; skipping bootstrap")
            return
        db.add(User(
            email=email,
            password_hash=hash_password(settings.admin_password),
            first_name=settings.admin_first_name or "Admin",
            last_name="",
            role=Role.ADMIN.value,
            status=RegStatus.APPROVED.value,
            is_active=True,
        ))
        db.commit()
        logger.info("Bootstrap administrator created: %s", email)
