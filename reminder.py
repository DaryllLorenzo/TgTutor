"""UC-001: envío real del recordatorio diario (disparado por /cron/reminder)."""

from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from typing import Any

from dotenv import load_dotenv
from psycopg.rows import dict_row
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram import Bot

from db import get_connection
from practice import select_exercise
from repositories import log_event, studied_today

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


def _plan_text(exercise: dict[str, Any] | None) -> tuple[str, InlineKeyboardMarkup]:
    plan = "\n".join(f"{i}. {skill}" for i, skill in enumerate(BLOCKS, start=1))
    warmup = exercise["prompt"] if exercise else "Hoy no hay ejercicio disponible."
    text = f"📅 Plan de hoy · 5 bloques de 5 min\n{plan}\n\n🔥 Calentamiento: {warmup}"
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("Comenzar ➡️", callback_data="menu:practicar")]
    ])
    return text, markup


def send_daily_reminders() -> dict[str, int]:
    """Devuelve {'sent': n, 'skipped': n, 'failed': n}."""
    result = {"sent": 0, "skipped": 0, "failed": 0}
    for user in enabled_users():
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
    return result
