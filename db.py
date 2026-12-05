"""Conexión a Postgres en Neon.

Uso:
    uv run python db.py        # prueba rápida de conexión
    from db import get_connection
"""

import os

import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection() -> psycopg.Connection:
    """Abre una conexión usando DATABASE_URL del .env."""
    return psycopg.connect(
        os.environ["DATABASE_URL"],
        # El endpoint pooler de Neon es PgBouncer: desactivar prepared
        # statements automáticos evita errores de "prepared statement exists".
        prepare_threshold=0,
    )


def main() -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            version = cur.fetchone()[0]
    print("Conexión a Neon OK ✅")
    print(version)


if __name__ == "__main__":
    main()
