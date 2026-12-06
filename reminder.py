"""UC-001: envío real del recordatorio diario (disparado por /cron/reminder).

Además del plan diario, los sábados (fecha local del usuario) envía la tarea de
escritura semanal si todavía no la entregó. También aplica el reset de racha del
UC-006 4c para usuarios inactivos ayer.
"""

from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
from psycopg.rows import dict_row
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram import Bot

from db import get_connection
from practice import select_exercise
from repositories import (
    assign_writing,
    log_event,
    reminded_today,
    reset_streak_if_inactive,
    studied_today,
    writing_submitted_this_week,
)
from writing import format_task, pick_task

load_dotenv()

BLOCKS = ("conjugacion", "casos", "verbos", "vocabulario", "oraciones")


def enabled_users() -> list[dict[str, Any]]:
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, telegram_id, timezone, target_language, current_streak FROM users "
            "WHERE reminder_enabled = TRUE AND deleted_at IS NULL"
        )
        return cur.fetchall()


async def _send(chat_id: int, text: str, markup: InlineKeyboardMarkup | None) -> None:
    async with Bot(os.environ["TELEGRAM_BOT_TOKEN"]) as bot:
        await bot.send_message(chat_id=chat_id, text=text, reply_markup=markup)


def _local_tz(name: str) -> Any:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return timezone.utc


def _is_saturday(user: dict[str, Any]) -> bool:
    """Python weekday(): lunes=0 ... sábado=5, domingo=6."""
    return datetime.now(_local_tz(user["timezone"])).weekday() == 5


def _plan_text(exercise: dict[str, Any] | None) -> tuple[str, InlineKeyboardMarkup]:
    plan = "\n".join(f"{i}. {skill}" for i, skill in enumerate(BLOCKS, start=1))
    warmup = exercise["prompt"] if exercise else "Hoy no hay ejercicio disponible."
    text = f"📅 Plan de hoy · 5 bloques de 5 min\n{plan}\n\n🔥 Calentamiento: {warmup}"
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("Comenzar ➡️", callback_data="menu:practicar")]
    ])
    return text, markup


def send_daily_reminders() -> dict[str, int]:
    """Devuelve {'sent', 'skipped', 'failed', 'writing'}."""
    result = {"sent": 0, "skipped": 0, "failed": 0, "writing": 0}
    reset_streak_if_inactive()

    for user in enabled_users():
        # El cron corre cada 15 min: si ya se le mandó hoy, no repetir.
        if reminded_today(user["id"]):
            continue

        # --- recordatorio diario (plan o refuerzo) ---
        if studied_today(user["id"]):
            text = f"Ya cumpliste hoy 🔥 racha: {user['current_streak']} días"
            markup = None
            event = "reminder_skipped"
            payload: dict[str, Any] = {"user_id": user["id"], "reason": "already_studied"}
        else:
            exercise = select_exercise(user["id"], lang=user["target_language"])
            text, markup = _plan_text(exercise)
            event = "reminder_sent"
            payload = {
                "user_id": user["id"],
                "exercise_id": exercise["id"] if exercise else None,
                "timezone": user["timezone"],
                "sent_at": datetime.now(timezone.utc).isoformat(),
            }
        try:
            asyncio.run(_send(user["telegram_id"], text, markup))
            log_event(event, user["id"], payload)
            result["skipped" if event == "reminder_skipped" else "sent"] += 1
        except Exception as exc:  # noqa: BLE001 - el cron debe seguir con los demás
            log_event("reminder_failed", user["id"], {"error": type(exc).__name__})
            result["failed"] += 1

        # --- tarea de escritura semanal (sábados) ---
        if _is_saturday(user) and not writing_submitted_this_week(user["id"]):
            task = pick_task()
            assign_writing(user["id"], task, "weekly")
            try:
                asyncio.run(_send(user["telegram_id"], format_task(task, source="weekly"), None))
                log_event("writing_assigned", user["id"], {"task_id": task["id"], "source": "weekly"})
                result["writing"] += 1
            except Exception as exc:  # noqa: BLE001
                log_event("reminder_failed", user["id"], {"error": type(exc).__name__})
                result["failed"] += 1

    return result