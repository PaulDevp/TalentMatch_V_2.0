from getpass import getpass

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .database import SessionLocal
from .models import RefreshToken, User
from .security import hash_password


def reset_admin_password(db: Session, email: str, new_password: str) -> None:
    admin = db.scalar(select(User).where(
        User.email == email.lower(),
        User.role == "ADMIN",
    ))
    if admin is None:
        raise LookupError(f"No existe una cuenta ADMIN para {email}.")

    admin.password_hash = hash_password(new_password)
    active_tokens = db.scalars(select(RefreshToken).where(
        RefreshToken.user_id == admin.id,
        RefreshToken.revoked.is_(False),
    ))
    for token in active_tokens:
        token.revoked = True
    db.commit()


def main() -> None:
    if settings.database_url.startswith("sqlite"):
        raise SystemExit("DATABASE_URL debe apuntar a PostgreSQL/Neon, no a SQLite.")

    password = getpass("Nueva contraseña del administrador (mínimo 10 caracteres): ")
    confirmation = getpass("Confirma la nueva contraseña: ")
    if len(password) < 10:
        raise SystemExit("La contraseña debe tener al menos 10 caracteres.")
    if password != confirmation:
        raise SystemExit("Las contraseñas no coinciden.")

    db = SessionLocal()
    try:
        reset_admin_password(db, settings.admin_email, password)
    except LookupError as error:
        raise SystemExit(str(error)) from error
    finally:
        db.close()

    print("Contraseña del administrador actualizada. Inicia sesión con la nueva contraseña.")


if __name__ == "__main__":
    main()
