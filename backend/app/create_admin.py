"""Creates (or resets) an administrator account. Use this in production where sample data is disabled.

    python -m app.create_admin --email you@example.org --first-name Asha

The password is read from the ADMIN_PASSWORD environment variable or prompted for (never passed as an argument).
"""
import argparse
import getpass
import os
import sys

from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import RegStatus, Role, User
from .schemas import _check_password
from .security import hash_password
from .seed import seed_locations


def main() -> int:
    parser = argparse.ArgumentParser(description="Create or reset an administrator account")
    parser.add_argument("--email", required=True)
    parser.add_argument("--first-name", default="Admin")
    parser.add_argument("--last-name", default="")
    args = parser.parse_args()

    password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Admin password: ")
    try:
        _check_password(password)
    except ValueError as exc:
        print(f"Invalid password: {exc}", file=sys.stderr)
        return 1

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_locations(db)
        user = db.scalar(select(User).where(User.email == args.email.lower()))
        if user:
            user.role, user.status, user.is_active = Role.ADMIN.value, RegStatus.APPROVED.value, True
            user.password_hash = hash_password(password)
            print("Existing user promoted to ADMIN and password reset")
        else:
            db.add(User(email=args.email.lower(), password_hash=hash_password(password), first_name=args.first_name,
                        last_name=args.last_name, role=Role.ADMIN.value, status=RegStatus.APPROVED.value))
            print("Administrator created")
        db.commit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
