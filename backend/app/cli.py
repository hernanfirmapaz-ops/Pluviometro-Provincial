"""Uso: python -m app.cli make-admin correo@dominio  |  python -m app.cli revoke-admin correo@dominio"""
import sys

from sqlalchemy import func, select

from .db import SessionLocal
from .models import AuditLog, User


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[1] not in ("make-admin", "revoke-admin"):
        sys.exit(__doc__)
    cmd, email = sys.argv[1], sys.argv[2].lower()
    with SessionLocal() as db:
        u = db.scalar(select(User).where(func.lower(User.email) == email))
        if not u:
            sys.exit(f"No existe un usuario con el correo {email}. Primero tiene que registrarse en la app.")
        before = u.is_admin
        u.is_admin = cmd == "make-admin"
        db.add(AuditLog(actor_user_id=None, action=cmd.upper().replace("-", "_"), entity_type="user", entity_id=u.id,
                        before_data={"is_admin": before}, after_data={"is_admin": u.is_admin}))
        db.commit()
        print(f"{email}: administrador = {u.is_admin}")


if __name__ == "__main__":
    main()
