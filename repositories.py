"""Acceso a datos de los UC-003, UC-005 y UC-002."""

from __future__ import annotations

import json
import math
from typing import Any

from psycopg import sql
from psycopg.rows import dict_row

from db import get_connection
from srs import RULES

SETTINGS_FIELDS = {
    "timezone", "reminder_time", "reminder_enabled", "target_language", "ui_language",
}

# Columnas explícitas (nunca SELECT */RETURNING *): así un ALTER TABLE que agrega
# una columna no cambia el "result type" de un plan en caché de PgBouncer.
USER_COLUMNS = (
    "id, telegram_id, username, first_name, target_language, ui_language, timezone, "
    "reminder_enabled, reminder_time, created_at, last_seen_at, deleted_at, "
    "xp_total, current_streak, longest_streak, days_practiced, pending_writing, "
    "pending_sentence"
)
CARD_COLUMNS = (
    "id, user_id, exercise_id, skill, lang, state, interval_days, ease_factor, "
    "repetitions, lapses, seen_count, correct_count, mastered_at, next_review_at, "
    "last_result, created_at, updated_at"
)
WRITING_COLUMNS = (
    "id, user_id, prompt, words, min_words, text, word_count, missing_words, "
    "meets_min, skill, source, ai_score, ai_feedback, ai_corrected, created_at"
)
VOICE_COLUMNS = (
    "id, categoria, titulo, ru, es, audio_path, peso, activo, created_at, updated_at"
)
SESSION_FIELDS = {
    "mode", "pending_exercise_id", "selected", "hint_shown", "gp_correct", "gp_wrong",
}
SESSION_COLUMNS = (
    "mode, pending_exercise_id, selected, hint_shown, gp_correct, gp_wrong, updated_at"
)


def level_for(xp: int) -> int:
    """UC-006 BR-02: N1=0, N2=100, N3=300, N4=600, N5=1000..."""
    return math.floor((math.sqrt(1 + 8 * xp / 100) - 1) / 2) + 1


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
            f"ON CONFLICT (telegram_id) DO NOTHING RETURNING {USER_COLUMNS}",
            (telegram_id, username, first_name),
        )
        user = cur.fetchone()
        created = user is not None
        if user is None:
            cur.execute(
                "UPDATE users SET username = %s, first_name = %s, last_seen_at = now() "
                f"WHERE telegram_id = %s RETURNING {USER_COLUMNS}",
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
        "UPDATE users SET {}, last_seen_at = now() WHERE telegram_id = {} RETURNING "
        + USER_COLUMNS
    ).format(assignments, sql.Placeholder())
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(query, [*updates.values(), telegram_id])
        user = cur.fetchone()
        cur.execute(
            "INSERT INTO events (event_type, user_id, payload) VALUES ('user_updated', %s, %s::jsonb)",
            (user["id"], json.dumps({"fields": list(updates)})),
        )
    return user


def load_session(user_id: int) -> dict[str, Any]:
    """Estado persistido de la sesión de práctica (sobrevive a reinicios).

    Guarda el ejercicio en curso, la selección parcial de `multiple_select`, si se
    mostró la pista y los contadores de la serie de género/plural.
    """
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT {SESSION_COLUMNS} FROM practice_sessions WHERE user_id = %s",
            (user_id,),
        )
        session = cur.fetchone()
        if session is None:
            cur.execute(
                "INSERT INTO practice_sessions (user_id) VALUES (%s) "
                "ON CONFLICT (user_id) DO NOTHING",
                (user_id,),
            )
            cur.execute(
                f"SELECT {SESSION_COLUMNS} FROM practice_sessions WHERE user_id = %s",
                (user_id,),
            )
            session = cur.fetchone()
    return session


def save_session(user_id: int, **fields: Any) -> None:
    """Actualiza sólo campos conocidos de la sesión (crea la fila si no existe)."""
    updates = {k: v for k, v in fields.items() if k in SESSION_FIELDS}
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO practice_sessions (user_id) VALUES (%s) "
            "ON CONFLICT (user_id) DO NOTHING",
            (user_id,),
        )
        if not updates:
            return
        assignments = sql.SQL(", ").join(
            sql.SQL("{} = {}").format(sql.Identifier(k), sql.Placeholder())
            for k in updates
        )
        query = sql.SQL(
            "UPDATE practice_sessions SET {}, updated_at = now() WHERE user_id = {}"
        ).format(assignments, sql.Placeholder())
        cur.execute(query, [*updates.values(), user_id])


def clear_pending_exercise(user_id: int) -> None:
    """Cierra el ejercicio en curso sin tocar los contadores de la sesión gp."""
    save_session(
        user_id, pending_exercise_id=None, selected=[], hint_shown=False,
    )


def bump_series(user_id: int, correct: bool) -> None:
    """Suma un acierto o un error a la serie activa (género/plural o sufijos).

    Las columnas se llaman `gp_correct`/`gp_wrong` por historia, pero guardan los
    contadores de la serie que esté en curso: sólo hay una activa por usuario.
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO practice_sessions (user_id) VALUES (%s) "
            "ON CONFLICT (user_id) DO NOTHING",
            (user_id,),
        )
        cur.execute(
            "UPDATE practice_sessions SET gp_correct = gp_correct + %s, "
            "gp_wrong = gp_wrong + %s, updated_at = now() WHERE user_id = %s",
            (1 if correct else 0, 0 if correct else 1, user_id),
        )


def reset_series(user_id: int) -> None:
    """Reinicia los contadores de la serie activa."""
    save_session(user_id, gp_correct=0, gp_wrong=0)


def due_exercise_ids(user_id: int, limit: int = 20, en_practica: bool = True) -> list[str]:
    """IDs con repaso vencido. `en_practica` separa el pool de /practicar del propio."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT c.exercise_id FROM cards c "
            "JOIN exercises e ON e.id = c.exercise_id "
            "WHERE c.user_id = %s AND c.next_review_at <= now() "
            "AND e.activo = TRUE AND e.en_practica = %s "
            "ORDER BY c.next_review_at ASC LIMIT %s",
            (user_id, en_practica, limit),
        )
        return [row[0] for row in cur.fetchall()]


_LOCAL_TZ_SQL = "COALESCE((SELECT timezone FROM users WHERE id = %s), 'UTC')"


def _local_today_sql() -> str:
    """Fecha local del usuario (consume un `%s` para el timezone)."""
    return f"(now() AT TIME ZONE {_LOCAL_TZ_SQL})::date"


def _local_date_sql(column: str) -> str:
    """Fecha local de un timestamptz (consume un `%s` para el timezone).

    Nunca usar `columna::date`: eso usa la zona de la sesión (UTC) y hacía que
    los intentos de la tarde/noche se contaran al día siguiente.
    """
    return f"({column} AT TIME ZONE {_LOCAL_TZ_SQL})::date"


def attempted_today_ids(user_id: int) -> set[str]:
    """Ejercicios ya respondidos en la fecha local del usuario."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT DISTINCT exercise_id FROM exercise_attempts WHERE user_id = %s "
            f"AND {_local_date_sql('answered_at')} = {_local_today_sql()}",
            (user_id, user_id, user_id),
        )
        return {row[0] for row in cur.fetchall()}


def daily_progress(
    user_id: int, skills: list[str] | tuple[str, ...] | None = None,
    en_practica: bool | None = True,
) -> dict[str, int]:
    """UC-006/UX: total, correctas e incorrectas del día local.

    Por defecto cuenta sólo el pool de /practicar (`en_practica = TRUE`), así los
    comandos propios no consumen el tope diario. Con `en_practica = None` cuenta
    todo el día (practicar + género/plural); con `skills` se acota a esas skills.
    """
    where = [
        "a.user_id = %s",
        f"{_local_date_sql('a.answered_at')} = {_local_today_sql()}",
    ]
    params: list[Any] = [user_id, user_id, user_id]
    if en_practica is not None:
        where.append("e.en_practica = %s")
        params.append(en_practica)
    if skills:
        where.append("e.skill = ANY(%s)")
        params.append(list(skills))
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT count(*) AS total, "
            "count(*) FILTER (WHERE a.is_correct) AS correct, "
            "count(*) FILTER (WHERE NOT a.is_correct) AS wrong "
            "FROM exercise_attempts a JOIN exercises e ON e.id = a.exercise_id "
            "WHERE " + " AND ".join(where),
            params,
        )
        return cur.fetchone()


def seen_exercise_ids(user_id: int) -> set[str]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT exercise_id FROM cards WHERE user_id = %s", (user_id,))
        return {row[0] for row in cur.fetchall()}


def user_cards(user_id: int) -> dict[str, dict[str, Any]]:
    """Estado de todas las tarjetas del usuario, indexado por exercise_id.

    La selección (UC-002 BR-07) lo usa para priorizar no vistos / no dominados y
    para no volver a mostrar lo recién repasado.
    """
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT exercise_id, skill, state, interval_days, ease_factor, repetitions, "
            "lapses, seen_count, correct_count, mastered_at, next_review_at, updated_at "
            "FROM cards WHERE user_id = %s",
            (user_id,),
        )
        return {row["exercise_id"]: row for row in cur.fetchall()}


def mastered_count(user_id: int) -> int:
    """Cuántos ejercicios el usuario ya domina (retirados del pool diario)."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT count(*) FROM cards WHERE user_id = %s AND mastered_at IS NOT NULL",
            (user_id,),
        )
        return cur.fetchone()[0]


def studied_today(user_id: int) -> bool:
    """True si hay al menos un intento en la fecha local del usuario."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM exercise_attempts WHERE user_id = %s "
            f"AND {_local_date_sql('answered_at')} = {_local_today_sql()} "
            "LIMIT 1",
            (user_id, user_id, user_id),
        )
        return cur.fetchone() is not None


def reminded_today(user_id: int) -> bool:
    """True si ya se le envió (o se decidió no enviar) el recordatorio hoy."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM events e JOIN users u ON u.id = e.user_id "
            "WHERE e.user_id = %s "
            "AND e.event_type IN ('reminder_sent', 'reminder_skipped') "
            "AND (e.created_at AT TIME ZONE u.timezone)::date "
            "= (now() AT TIME ZONE u.timezone)::date LIMIT 1",
            (user_id,),
        )
        return cur.fetchone() is not None


def fetch_exercise(exercise_id: str) -> dict[str, Any] | None:
    """Un ejercicio por id (para retomar la sesión después de un reinicio)."""
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, tipo, skill, lang, nivel, prompt, payload, activo "
            "FROM exercises WHERE id = %s",
            (exercise_id,),
        )
        return cur.fetchone()


def fetch_exercises(
    ids: list[str] | None = None, skill: str | None = None,
    skills: list[str] | tuple[str, ...] | None = None,
    lang: str = "ru", en_practica: bool | None = True,
) -> list[dict[str, Any]]:
    """Ejercicios activos. `en_practica` filtra el pool (None = sin filtro)."""
    where = ["activo = TRUE", "lang = %s"]
    params: list[Any] = [lang]
    if ids is not None:
        where.append("id = ANY(%s)")
        params.append(ids)
    if skill:
        where.append("skill = %s")
        params.append(skill)
    if skills:
        where.append("skill = ANY(%s)")
        params.append(list(skills))
    if en_practica is not None:
        where.append("en_practica = %s")
        params.append(en_practica)
    query = (
        "SELECT id, tipo, skill, lang, nivel, prompt, payload FROM exercises WHERE "
        + " AND ".join(where)
        + " ORDER BY orden, id"
    )
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(query, params)
        return cur.fetchall()


def insert_attempt(
    user_id: int, exercise_id: str, skill: str, raw: str | None,
    normalized: str | None, correct: bool,
) -> None:
    """UC-005 BR-07: se llama SIEMPRE antes de review_card."""
    update_streak_if_first(user_id)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO exercise_attempts (user_id, exercise_id, skill, raw_answer, normalized_answer, is_correct) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (user_id, exercise_id, skill, raw, normalized, correct),
        )
        cur.execute(
            "UPDATE users SET days_practiced = ("
            f"SELECT count(DISTINCT {_local_date_sql('answered_at')}) "
            "FROM exercise_attempts WHERE user_id = %s"
            ") WHERE id = %s",
            (user_id, user_id, user_id),
        )


def update_streak_if_first(user_id: int) -> None:
    """UC-006 4b: actualiza la racha sólo en el primer intento del día local."""
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT count(*) AS n FROM exercise_attempts WHERE user_id = %s "
            f"AND {_local_date_sql('answered_at')} = {_local_today_sql()}",
            (user_id, user_id, user_id),
        )
        if cur.fetchone()["n"] > 0:
            return
        cur.execute(
            "SELECT 1 FROM exercise_attempts WHERE user_id = %s "
            f"AND {_local_date_sql('answered_at')} = {_local_today_sql()} - interval '1 day' "
            "LIMIT 1",
            (user_id, user_id, user_id),
        )
        yesterday = cur.fetchone() is not None
        cur.execute(
            "UPDATE users SET current_streak = CASE WHEN %s THEN current_streak + 1 ELSE 1 END, "
            "longest_streak = GREATEST(longest_streak, "
            "CASE WHEN %s THEN current_streak + 1 ELSE 1 END) WHERE id = %s",
            (yesterday, yesterday, user_id),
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
            f"SELECT {CARD_COLUMNS} FROM cards WHERE user_id = %s AND exercise_id = %s FOR UPDATE",
            (user_id, exercise_id),
        )
        card = cur.fetchone()
        if card is None:
            raise RuntimeError(f"No se pudo crear la card para {exercise_id}")

        # UC-002 BR-05: una misma card no se revisa dos veces en el día local.
        cur.execute(
            "SELECT 1 FROM events WHERE event_type = 'card_reviewed' AND user_id = %s "
            "AND payload->>'card_id' = %s "
            f"AND {_local_date_sql('created_at')} = {_local_today_sql()} "
            "LIMIT 1",
            (user_id, str(card["id"]), user_id, user_id),
        )
        if cur.fetchone():
            return {
                "state": card["state"], "interval_days": card["interval_days"],
                "ease_factor": float(card["ease_factor"]),
                "mastered": card["mastered_at"] is not None,
                "skipped": "already_reviewed_today",
            }

        ease = float(card["ease_factor"])
        interval = int(card["interval_days"])
        seen_count = int(card["seen_count"]) + 1
        correct_count = int(card["correct_count"]) + (1 if correct else 0)
        mastered = card["mastered_at"] is not None
        if correct:
            new_interval = max(1, round(interval * ease)) if interval > 0 else 1
            new_ease = min(2.8, round(ease + 0.1, 2))
            repetitions = card["repetitions"] + 1
            lapses = card["lapses"]
            # UC-002 BR-08: la maestría se evalúa con los contadores ya actualizados.
            if RULES.is_mastered(correct_count, seen_count, new_interval, new_ease):
                new_interval = RULES.maintenance_interval(new_interval)
                mastered = True
            state = "review" if new_interval > 1 else "learning"
        else:
            new_interval = 1
            new_ease = max(1.3, round(ease - 0.2, 2))
            repetitions = card["repetitions"]
            lapses = card["lapses"] + 1
            mastered = False  # un fallo devuelve la tarjeta al pool normal
            state = "relearning"

        cur.execute(
            "UPDATE cards SET state = %s, interval_days = %s, ease_factor = %s, "
            "repetitions = %s, lapses = %s, seen_count = %s, correct_count = %s, "
            "mastered_at = CASE WHEN %s THEN COALESCE(mastered_at, now()) ELSE NULL END, "
            "next_review_at = now() + (%s * interval '1 day'), "
            "last_result = %s, updated_at = now() WHERE id = %s",
            (state, new_interval, new_ease, repetitions, lapses, seen_count,
             correct_count, mastered, new_interval, correct, card["id"]),
        )
        # UC-006 BR-01: XP según el estado de la card ANTES de revisar.
        xp = {"review": 10, "learning": 5, "new": 2}.get(card["state"], 2) if correct else 0
        if xp:
            cur.execute("UPDATE users SET xp_total = xp_total + %s WHERE id = %s", (xp, user_id))
            cur.execute(
                "SELECT xp FROM skill_progress WHERE user_id = %s AND skill = %s",
                (user_id, card["skill"]),
            )
            row = cur.fetchone()
            total_skill_xp = (row["xp"] if row else 0) + xp
            cur.execute(
                "INSERT INTO skill_progress (user_id, skill, xp, level) VALUES (%s, %s, %s, %s) "
                "ON CONFLICT (user_id, skill) DO UPDATE SET xp = EXCLUDED.xp, level = EXCLUDED.level",
                (user_id, card["skill"], total_skill_xp, level_for(total_skill_xp)),
            )
        cur.execute(
            "INSERT INTO events (event_type, user_id, payload) VALUES ('card_reviewed', %s, %s::jsonb)",
            (user_id, json.dumps({
                "card_id": card["id"], "exercise_id": exercise_id, "correct": correct,
                "new_interval": new_interval, "ease_factor": new_ease, "state": state,
            }, ensure_ascii=False)),
        )
    return {"state": state, "interval_days": new_interval, "ease_factor": new_ease,
            "mastered": mastered}


def skill_breakdown(user_id: int, today: bool = False) -> list[dict[str, Any]]:
    """Clasificación por skill: cuántas y cuántas bien/mal (hoy o histórico)."""
    where = "user_id = %s" + (
        f" AND {_local_date_sql('answered_at')} = {_local_today_sql()}" if today else ""
    )
    params: list[Any] = [user_id]
    if today:
        params.extend([user_id, user_id])
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT skill, count(*) AS total, "
            "count(*) FILTER (WHERE is_correct) AS correct, "
            "count(*) FILTER (WHERE NOT is_correct) AS wrong "
            f"FROM exercise_attempts WHERE {where} GROUP BY skill ORDER BY skill",
            params,
        )
        return cur.fetchall()


def profile_stats(user_id: int) -> dict[str, Any]:
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT xp_total, current_streak, longest_streak, days_practiced FROM users WHERE id = %s",
            (user_id,),
        )
        user = cur.fetchone()
        cur.execute(
            "SELECT skill, xp, level FROM skill_progress WHERE user_id = %s ORDER BY skill",
            (user_id,),
        )
        skills = cur.fetchall()
        cur.execute("SELECT count(*) AS n FROM exercise_attempts WHERE user_id = %s", (user_id,))
        total = cur.fetchone()["n"]
        cur.execute("SELECT count(*) AS n FROM writing_submissions WHERE user_id = %s", (user_id,))
        writings = cur.fetchone()["n"]
    return {**user, "skills": skills, "total_attempts": total, "writing_count": writings}


def save_writing(
    user_id: int, prompt: str, words: list[str], min_words: int, text: str,
    word_count: int, missing_words: list[str], meets_min: bool, skill: str | None,
    source: str = "free",
    ai_score: int | None = None, ai_feedback: str | None = None,
    ai_corrected: str | None = None,
) -> dict[str, Any]:
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "INSERT INTO writing_submissions "
            "(user_id, prompt, words, min_words, text, word_count, missing_words, meets_min, "
            "skill, source, ai_score, ai_feedback, ai_corrected) "
            "VALUES (%s, %s, %s::text[], %s, %s, %s, %s::text[], %s, %s, %s, %s, %s, %s) "
            "RETURNING id, created_at",
            (user_id, prompt, words, min_words, text, word_count, missing_words, meets_min,
             skill, source, ai_score, ai_feedback, ai_corrected),
        )
        row = cur.fetchone()
        cur.execute(
            "INSERT INTO events (event_type, user_id, payload) VALUES ('writing_submitted', %s, %s::jsonb)",
            (user_id, json.dumps({
                "id": row["id"], "word_count": word_count,
                "meets_min": meets_min, "source": source, "ai_score": ai_score,
            })),
        )
    return {"id": row["id"], "created_at": row["created_at"]}


def assign_writing(user_id: int, task: dict[str, Any], source: str) -> None:
    """Guarda la tarea de escritura pendiente (la lee on_text aunque venga del cron)."""
    payload = {**task, "source": source}
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE users SET pending_writing = %s::jsonb WHERE id = %s",
            (json.dumps(payload, ensure_ascii=False), user_id),
        )


def clear_pending_writing(user_id: int) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE users SET pending_writing = NULL WHERE id = %s", (user_id,))


def assign_sentence_task(user_id: int, task: dict[str, Any]) -> None:
    """Guarda la consigna de /oracionia pendiente de respuesta."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE users SET pending_sentence = %s::jsonb WHERE id = %s",
            (json.dumps(task, ensure_ascii=False), user_id),
        )


def clear_pending_sentence(user_id: int) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE users SET pending_sentence = NULL WHERE id = %s", (user_id,))


def writing_submitted_this_week(user_id: int) -> bool:
    """True si ya entregó una tarea semanal en la semana local (lunes-domingo)."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM writing_submissions w "
            "JOIN users u ON u.id = w.user_id "
            "WHERE w.user_id = %s AND w.source = 'weekly' "
            "AND (w.created_at AT TIME ZONE u.timezone)::date "
            ">= date_trunc('week', now() AT TIME ZONE u.timezone)::date LIMIT 1",
            (user_id,),
        )
        return cur.fetchone() is not None


def writing_stats(user_id: int) -> dict[str, Any]:
    """Estadísticas de escritura para ver progreso en el tiempo."""
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT count(*) AS total, "
            "coalesce(round(avg(word_count)), 0) AS avg_words, "
            "coalesce(max(word_count), 0) AS max_words, "
            "coalesce(min(word_count), 0) AS min_words, "
            "count(*) FILTER (WHERE meets_min) AS meets, "
            "count(*) FILTER (WHERE source = 'weekly') AS weekly "
            "FROM writing_submissions WHERE user_id = %s",
            (user_id,),
        )
        stats = cur.fetchone()
        cur.execute(
            "SELECT id, word_count, meets_min, source, created_at "
            "FROM writing_submissions WHERE user_id = %s "
            "ORDER BY created_at DESC LIMIT 5",
            (user_id,),
        )
        stats["recent"] = cur.fetchall()
    return stats


def get_writing(user_id: int, writing_id: int) -> dict[str, Any] | None:
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT {WRITING_COLUMNS} FROM writing_submissions WHERE id = %s AND user_id = %s",
            (writing_id, user_id),
        )
        return cur.fetchone()


def all_writings(user_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, prompt, text, word_count, min_words, meets_min, source, ai_score, created_at "
            "FROM writing_submissions WHERE user_id = %s ORDER BY created_at ASC",
            (user_id,),
        )
        return cur.fetchall()


def reset_streak_if_inactive() -> int:
    """UC-006 4c: resetea la racha de quien no practicó ayer ni hoy (fecha local)."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE users u SET current_streak = 0 "
            "WHERE u.current_streak > 0 AND u.deleted_at IS NULL "
            "AND NOT EXISTS ("
            "  SELECT 1 FROM exercise_attempts a "
            "  WHERE a.user_id = u.id "
            "  AND (a.answered_at AT TIME ZONE u.timezone)::date "
            ">= (now() AT TIME ZONE u.timezone)::date - 1"
            ")"
        )
        return cur.rowcount


def vocabulary_random(n: int) -> list[dict[str, Any]]:
    """Devuelve n palabras al azar del pool de /vocabulary (solo activas)."""
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, palabra, pronunciacion, tipo, genero, traduccion, nivel "
            "FROM vocabulary_words WHERE activo = TRUE "
            "ORDER BY random() LIMIT %s",
            (n,),
        )
        return cur.fetchall()


def active_voices(categoria: str | None = None) -> list[dict[str, Any]]:
    where = "activo = TRUE"
    params: list[Any] = []
    if categoria:
        where += " AND categoria = %s"
        params.append(categoria)
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT {VOICE_COLUMNS} FROM voice_lines WHERE {where} ORDER BY id", params)
        return cur.fetchall()


def last_voice_sent_at(user_id: int) -> Any:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT max(sent_at) FROM voice_sends WHERE user_id = %s", (user_id,))
        return cur.fetchone()[0]


def log_voice_sent(user_id: int, voice_id: str) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO voice_sends (user_id, voice_id) VALUES (%s, %s)",
            (user_id, voice_id),
        )
        cur.execute(
            "INSERT INTO events (event_type, user_id, payload) VALUES ('voice_sent', %s, %s::jsonb)",
            (user_id, json.dumps({"voice_id": voice_id})),
        )


def user_xp(user_id: int) -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT xp_total FROM users WHERE id = %s", (user_id,))
        return cur.fetchone()[0]


def days_since_last_attempt(user_id: int) -> float | None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT extract(day FROM now() - max(answered_at)) FROM exercise_attempts WHERE user_id = %s",
            (user_id,),
        )
        value = cur.fetchone()[0]
        return float(value) if value is not None else None


def recent_accuracy(user_id: int, limit: int = 5) -> tuple[int, int]:
    """Devuelve (correctas, total) de los últimos N intentos."""
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT is_correct FROM exercise_attempts WHERE user_id = %s "
            "ORDER BY answered_at DESC LIMIT %s",
            (user_id, limit),
        )
        rows = cur.fetchall()
        return sum(1 for r in rows if r["is_correct"]), len(rows)


def writing_history(user_id: int, limit: int = 5) -> list[dict[str, Any]]:
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, word_count, meets_min, source, ai_score, created_at, left(text, 120) AS preview "
            "FROM writing_submissions WHERE user_id = %s ORDER BY created_at DESC LIMIT %s",
            (user_id, limit),
        )
        return cur.fetchall()
