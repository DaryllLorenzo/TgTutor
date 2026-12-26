"""Puebla la tabla vocabulary_words con el pool de /vocabulary.

Uso:
    uv run python scripts/seed_vocabulary.py   # upsert idempotente en Neon

Lee scripts/vocabulary_data.py e inserta (ON CONFLICT) cada palabra.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from db import get_connection
from vocabulary_data import VOCABULARY  # noqa: E402


def main() -> None:
    with get_connection() as conn, conn.cursor() as cur:
        for w in VOCABULARY:
            cur.execute(
                "INSERT INTO vocabulary_words "
                "(palabra, pronunciacion, tipo, genero, traduccion, nivel, activo) "
                "VALUES (%s, %s, %s, %s, %s, %s, TRUE) "
                "ON CONFLICT (palabra, tipo) DO UPDATE SET "
                "pronunciacion = EXCLUDED.pronunciacion, "
                "genero = EXCLUDED.genero, "
                "traduccion = EXCLUDED.traduccion, "
                "nivel = EXCLUDED.nivel, "
                "activo = TRUE",
                (
                    w["palabra"], w["pronunciacion"], w["tipo"],
                    w.get("genero"), w["traduccion"], w["nivel"],
                ),
            )
        cur.execute("SELECT count(*) FROM vocabulary_words WHERE activo = TRUE")
        n = cur.fetchone()[0]
    print(f"OK: {n} palabras activas en vocabulary_words.")


if __name__ == "__main__":
    main()
