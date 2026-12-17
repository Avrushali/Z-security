from __future__ import annotations

import argparse
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import Role, User, UserRole


def seed_roles_and_users(
    admin_email: str = "admin@zsecurity.local",
    admin_password: str = "Admin@12345",
    guard_email: str = "guard1@zsecurity.local",
    guard_password: str = "Guard@12345",
) -> None:
    db = SessionLocal()
    try:
        roles_spec = [
            ("ADMIN", "Society Administrator"),
            ("SECURITY", "Security Personnel"),
        ]
        role_map: dict[str, Role] = {}
        for code, name in roles_spec:
            role = db.query(Role).filter(Role.code == code).first()
            if not role:
                role = Role(code=code, name=name)
                db.add(role)
                db.flush()
            role_map[code] = role

        users_spec = [
            (admin_email.lower(), "Society Admin", admin_password, "ADMIN"),
            (guard_email.lower(), "Gate Security Guard", guard_password, "SECURITY"),
        ]
        for email, full_name, pwd, role_code in users_spec:
            user = db.query(User).filter(User.email == email).first()
            if not user:
                user = User(
                    full_name=full_name,
                    email=email,
                    password_hash=hash_password(pwd),
                    is_active=True,
                )
                db.add(user)
                db.flush()

            has_role = (
                db.query(UserRole)
                .filter(UserRole.user_id == user.id, UserRole.role_id == role_map[role_code].id)
                .first()
            )
            if not has_role:
                db.add(UserRole(user_id=user.id, role_id=role_map[role_code].id))

        db.commit()
        print("Seeded roles (ADMIN, SECURITY) and initial local accounts.")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed initial RBAC roles and local users.")
    parser.add_argument("--admin-email", default="admin@zsecurity.local")
    parser.add_argument("--admin-password", default="Admin@12345")
    parser.add_argument("--guard-email", default="guard1@zsecurity.local")
    parser.add_argument("--guard-password", default="Guard@12345")
    args = parser.parse_args()

    seed_roles_and_users(
        admin_email=args.admin_email,
        admin_password=args.admin_password,
        guard_email=args.guard_email,
        guard_password=args.guard_password,
    )


if __name__ == "__main__":
    main()
