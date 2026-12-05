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
        # El endpoint pooler de Neon es PgBouncer: los prepared statements no son
        # compatibles salvo que el middleware lo declare. Se desactivan con None
        # (0 NO desactiva: prepara tras la 1ª ejecución) para evitar el error
        # "cached plan must not change result type" después de una migración.
        prepare_threshold=None,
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
