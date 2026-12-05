"""Acceso a datos de los UC-003, UC-005 y UC-002."""

from __future__ import annotations

import json
from typing import Any

from psycopg import sql
from psycopg.rows import dict_row

from db import get_connection

SETTINGS_FIELDS = {
    "timezone", "reminder_time", "reminder_enabled", "target_language", "ui_language",
}


def log_event(event_type: str, user_id: int | None, payload: dict[str, Any]) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO events (event_type, user_id, payload) VALUES (%s, %s, %s::jsonb)",
            (event_type, user_id, json.dumps(payload, ensure_ascii=False)),
        )


def get_or_create_user(telegram_id: int, username: str | None, first_name: str | None) -> dict[str, Any]:
    """UC-003: alta idempotente por telegram_id (race condition = ON CONFLICT)."""
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "INSERT INTO users (telegram_id, username, first_name) VALUES (%s, %s, %s) "
            "ON CONFLICT (telegram_id) DO NOTHING RETURNING *",
            (telegram_id, username, first_name),
        )
        user = cur.fetchone()
        created = user is not None
        if user is None:
            cur.execute(
                "UPDATE users SET username = %s, first_name = %s, last_seen_at = now() "
                "WHERE telegram_id = %s RETURNING *",
                (username, first_name, telegram_id),
            )
            user = cur.fetchone()
        if created:
            cur.execute(
                "INSERT INTO events (event_type, user_id, payload) VALUES ('user_created', %s, %s::jsonb)",
                (user["id"], json.dumps({"telegram_id": telegram_id})),
            )
    return user


def update_user_settings(telegram_id: int, **fields: Any) -> dict[str, Any]:
    """UC-003 4b: actualiza sólo columnas permitidas."""
    updates = {k: v for k, v in fields.items() if k in SETTINGS_FIELDS}
    if not updates:
        return get_or_create_user(telegram_id, None, None)
    assignments = sql.SQL(", ").join(
        sql.SQL("{} = {}").format(sql.Identifier(k), sql.Placeholder()) for k in updates
    )
    query = sql.SQL(
        "UPDATE users SET {}, last_seen_at = now() WHERE telegram_id = {} RETURNING *"
    ).format(assignments, sql.Placeholder())
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(query, [*updates.values(), telegram_id])
        user = cur.fetchone()
        cur.execute(
            "INSERT INTO events (event_type, user_id, payload) VALUES ('user_updated', %s, %s::jsonb)",
            (user["id"], json.dumps({"fields": list(updates)})),
        )
    return user


def due_exercise_ids(user_id: int, limit: int = 20) -> list[str]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT exercise_id FROM cards WHERE user_id = %s AND next_review_at <= now() "
            "ORDER BY next_review_at ASC LIMIT %s",
            (user_id, limit),
        )
        return [row[0] for row in cur.fetchall()]


def _local_today_sql() -> str:
    return (
        "(now() AT TIME ZONE COALESCE((SELECT timezone FROM users WHERE id = %s), 'UTC'))::date"
    )


def attempted_today_ids(user_id: int) -> set[str]:
    """Ejercicios ya respondidos en la fecha local del usuario."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT DISTINCT exercise_id FROM exercise_attempts WHERE user_id = %s "
            f"AND answered_at::date = {_local_today_sql()}",
            (user_id, user_id),
        )
        return {row[0] for row in cur.fetchall()}


def daily_progress(user_id: int) -> dict[str, int]:
    """UC-006/UX: total, correctas e incorrectas del día local."""
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT count(*) AS total, "
            "count(*) FILTER (WHERE is_correct) AS correct, "
            "count(*) FILTER (WHERE NOT is_correct) AS wrong "
            "FROM exercise_attempts WHERE user_id = %s "
            f"AND answered_at::date = {_local_today_sql()}",
            (user_id, user_id),
        )
        return cur.fetchone()


def seen_exercise_ids(user_id: int) -> set[str]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT exercise_id FROM cards WHERE user_id = %s", (user_id,))
        return {row[0] for row in cur.fetchall()}


def studied_today(user_id: int) -> bool:
    """True si hay al menos un intento en la fecha local del usuario."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM exercise_attempts WHERE user_id = %s "
            "AND answered_at::date = "
            "(now() AT TIME ZONE COALESCE((SELECT timezone FROM users WHERE id = %s), 'UTC'))::date "
            "LIMIT 1",
            (user_id, user_id),
        )
        return cur.fetchone() is not None


def fetch_exercises(ids: list[str] | None = None, skill: str | None = None, lang: str = "ru") -> list[dict[str, Any]]:
    where = ["activo = TRUE", "lang = %s"]
    params: list[Any] = [lang]
    if ids:
        where.append("id = ANY(%s)")
        params.append(ids)
    if skill:
        where.append("skill = %s")
        params.append(skill)
    query = (
        "SELECT id, tipo, skill, lang, nivel, prompt, payload FROM exercises WHERE "
        + " AND ".join(where)
        + " ORDER BY orden, id"
    )
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(query, params)
        return cur.fetchall()


def insert_attempt(
    user_id: int, exercise_id: str, raw: str | None, normalized: str | None, correct: bool,
) -> None:
    """UC-005 BR-07: se llama SIEMPRE antes de review_card."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO exercise_attempts (user_id, exercise_id, raw_answer, normalized_answer, is_correct) "
            "VALUES (%s, %s, %s, %s, %s)",
            (user_id, exercise_id, raw, normalized, correct),
        )


def review_card(user_id: int, exercise_id: str, correct: bool) -> dict[str, Any]:
    """UC-002: algoritmo de repetición espaciada (binario correcto/incorrecto)."""
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "INSERT INTO cards (user_id, exercise_id, skill, lang) "
            "SELECT %s, %s, skill, lang FROM exercises WHERE id = %s "
            "ON CONFLICT (user_id, exercise_id) DO NOTHING",
            (user_id, exercise_id, exercise_id),
        )
        cur.execute(
            "SELECT * FROM cards WHERE user_id = %s AND exercise_id = %s FOR UPDATE",
            (user_id, exercise_id),
        )
        card = cur.fetchone()
        if card is None:
            raise RuntimeError(f"No se pudo crear la card para {exercise_id}")

        # UC-002 BR-05: una misma card no se revisa dos veces en el día local.
        cur.execute(
            "SELECT 1 FROM events WHERE event_type = 'card_reviewed' AND user_id = %s "
            "AND payload->>'card_id' = %s "
            "AND created_at::date = "
            "(now() AT TIME ZONE COALESCE((SELECT timezone FROM users WHERE id = %s), 'UTC'))::date "
            "LIMIT 1",
            (user_id, str(card["id"]), user_id),
        )
        if cur.fetchone():
            return {
                "state": card["state"], "interval_days": card["interval_days"],
                "ease_factor": float(card["ease_factor"]), "skipped": "already_reviewed_today",
            }

        ease = float(card["ease_factor"])
        interval = int(card["interval_days"])
        if correct:
            new_interval = max(1, round(interval * ease)) if interval > 0 else 1
            new_ease = min(2.8, round(ease + 0.1, 2))
            repetitions = card["repetitions"] + 1
            lapses = card["lapses"]
            state = "review" if new_interval > 1 else "learning"
        else:
            new_interval = 1
            new_ease = max(1.3, round(ease - 0.2, 2))
            repetitions = card["repetitions"]
            lapses = card["lapses"] + 1
            state = "relearning"

        cur.execute(
            "UPDATE cards SET state = %s, interval_days = %s, ease_factor = %s, "
            "repetitions = %s, lapses = %s, next_review_at = now() + (%s * interval '1 day'), "
            "last_result = %s, updated_at = now() WHERE id = %s",
            (state, new_interval, new_ease, repetitions, lapses, new_interval, correct, card["id"]),
        )
        cur.execute(
            "INSERT INTO events (event_type, user_id, payload) VALUES ('card_reviewed', %s, %s::jsonb)",
            (user_id, json.dumps({
                "card_id": card["id"], "exercise_id": exercise_id, "correct": correct,
                "new_interval": new_interval, "ease_factor": new_ease, "state": state,
            }, ensure_ascii=False)),
        )
    return {"state": state, "interval_days": new_interval, "ease_factor": new_ease}
