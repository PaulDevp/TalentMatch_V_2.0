import os
import re

from dotenv import load_dotenv
from sqlalchemy import create_engine, text


load_dotenv()


def test_neon_connection() -> None:
    database_url = os.getenv("DATABASE_URL", "")
    if not database_url:
        raise RuntimeError("DATABASE_URL no está configurada en backend/.env")

    if database_url.startswith("sqlite"):
        raise RuntimeError(
            "DATABASE_URL todavía usa SQLite. Reemplázala por la cadena pooled de Neon."
        )

    if database_url.startswith("postgresql://"):
        database_url = re.sub(
            r"^postgresql:",
            "postgresql+psycopg:",
            database_url,
        )

    engine = create_engine(database_url, echo=False, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 'hello world'"))
            print(result.scalar_one())
    finally:
        engine.dispose()


if __name__ == "__main__":
    test_neon_connection()
