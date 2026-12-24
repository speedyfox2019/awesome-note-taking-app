"""Create the first admin from environment variables when none exists."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access import create_user, get_user_by_username
from app.models import User
from app.passwords import hash_password
from app.settings import get_bootstrap_admin_password, get_bootstrap_admin_username

logger = logging.getLogger(__name__)


def bootstrap_admin(db: Session) -> None:
    existing_admin = db.scalar(select(User).where(User.role == "admin").limit(1))
    if existing_admin is not None:
        return

    username = get_bootstrap_admin_username()
    password = get_bootstrap_admin_password()
    if not username or not password:
        raise RuntimeError(
            "No admin exists and BOOTSTRAP_ADMIN_USERNAME or "
            "BOOTSTRAP_ADMIN_PASSWORD is missing."
        )
    if len(username) > 64:
        raise RuntimeError("BOOTSTRAP_ADMIN_USERNAME must be 1-64 characters.")
    if len(password) < 8:
        raise RuntimeError("BOOTSTRAP_ADMIN_PASSWORD must be at least 8 characters.")
    if get_user_by_username(db, username) is not None:
        raise RuntimeError("Bootstrap username already exists and is not an admin.")

    create_user(
        db,
        username=username,
        password_hash=hash_password(password),
        role="admin",
    )
    db.commit()
    logger.info("Bootstrapped admin user %s", username)
