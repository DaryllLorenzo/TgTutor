"""Bot de Telegram: Fase 1 (UC-003, UC-005, UC-002).

Comandos:
    /start              alta del usuario y menú
    /config             ver/cambiar ajustes
    /practicar          siguiente ejercicio

Arrancar:
    uv run python bot.py
"""

from __future__ import annotations

import json
import logging
import os
import random
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputFile, Update
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from practice import build_feedback, evaluate, format_exercise, select_exercise
from reminder import send_daily_reminders
from writing import format_task, pick_task
from repositories import (
    active_voices,
    daily_progress,
    days_since_last_attempt,
    get_or_create_user,
    insert_attempt,
    last_voice_sent_at,
    level_for,
    log_event,
    log_voice_sent,
    profile_stats,
    recent_accuracy,
    review_card,
    save_writing,
    skill_breakdown,
    update_user_settings,
    user_xp,
    writing_history,
)

load_dotenv()

DAILY_GOAL = int(os.environ.get("DAILY_GOAL", "10"))
ADMIN_ID = os.environ.get("ADMIN_TELEGRAM_ID") or os.environ.get("ADMIN_ID")
VOICE_BASE_CHANCE = float(os.environ.get("VOICE_BASE_CHANCE", "0.03"))
VOICE_COOLDOWN_DAYS = int(os.environ.get("VOICE_COOLDOWN_DAYS", "7"))
TEST_AUDIO = os.environ.get("TEST_AUDIO", "").strip().lower() == "true"
REPO_ROOT = Path(__file__).resolve().parent
logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------- helpers

def ensure_user(update: Update) -> dict[str, Any]:
    telegram_user = update.effective_user
    return get_or_create_user(
        telegram_user.id,
        telegram_user.username,
        telegram_user.first_name,
    )


def is_private(update: Update) -> bool:
    """UC-003 BR-04: fase 1 sólo chats privados."""
    return update.effective_chat is not None and update.effective_chat.type == "private"


def is_allowed(update: Update) -> bool:
    """Fase 1: bot de uso personal, restringido a ADMIN_TELEGRAM_ID."""
    if not ADMIN_ID:
        return True  # desarrollo local sin la variable
    return str(update.effective_user.id) == ADMIN_ID


def voice_category(user_id: int, correct: bool, gap_days: float | None, level_up: bool) -> str:
    """Elige la categoría según el contexto de la sesión."""
    if gap_days is not None and gap_days >= 2:
        return "welcome_back"
    if not correct:
        return "encouragement"
    right, total = recent_accuracy(user_id, 5)
    if total >= 4 and right >= 4:
        return "excellent"
    if level_up:
        return "progress"
    return "normal"


async def maybe_send_voice(
    update: Update, user_id: int, correct: bool,
    gap_days: float | None, level_up: bool,
) -> None:
    """Voz de Любава: baja probabilidad + cooldown (no es un premio por respuesta)."""
    last = last_voice_sent_at(user_id)
    if last is not None and (datetime.now(timezone.utc) - last).days < VOICE_COOLDOWN_DAYS:
        return
    if random.random() > VOICE_BASE_CHANCE:
        return
    categoria = voice_category(user_id, correct, gap_days, level_up)
    voices = active_voices(categoria) or active_voices()
    if not voices:
        return
    choice = random.choices(voices, weights=[float(v["peso"]) for v in voices], k=1)[0]
    path = REPO_ROOT / choice["audio_path"]
    if not path.exists():
        return
    message = update.effective_message
    if message is None:
        return
    with open(path, "rb") as audio:
        await message.reply_voice(
            voice=InputFile(audio), caption=f"💬 {choice['es']}"
        )
    log_voice_sent(user_id, choice["id"])


async def send_test_audio(update: Update) -> None:
    """TEST_AUDIO=true: manda un audio al hacer /start (para probar sin esperar)."""
    voices = active_voices()
    if not voices:
        return
    choice = random.choice(voices)
    path = REPO_ROOT / choice["audio_path"]
    if not path.exists():
        return
    with open(path, "rb") as audio:
        await update.effective_message.reply_voice(
            voice=InputFile(audio), caption=f"💬 {choice['es']}"
        )


def menu_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✏️ Practicar", callback_data="menu:practicar")],
        [InlineKeyboardButton("⚙️ Config", callback_data="menu:config")],
    ])


async def send_exercise(update: Update, context: ContextTypes.DEFAULT_TYPE, skill: str | None = None) -> None:
    user = ensure_user(update)
    exercise = select_exercise(user["id"], skill=skill, lang=user["target_language"])
    if exercise is None:
        text = "No hay ejercicios disponibles para ese idioma/skill."
        markup = None
    else:
        text, markup = format_exercise(exercise)
        context.user_data["pending"] = {"exercise": exercise, "selected": set()}
        log_event("exercise_sent", user["id"], {
            "exercise_id": exercise["id"], "type": exercise["tipo"], "skill": exercise["skill"],
        })

    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=markup)
    else:
        await update.message.reply_text(text, reply_markup=markup)


async def finish_answer(update: Update, context: ContextTypes.DEFAULT_TYPE, kind: str, raw: str) -> None:
    pending = context.user_data.get("pending")
    if not pending:
        return
    exercise = pending["exercise"]
    user = ensure_user(update)
    gap_before = days_since_last_attempt(user["id"])
    xp_before = user["xp_total"]

    correct, raw_answer, normalized = evaluate(
        exercise, raw, kind, selected=pending.get("selected") if kind == "done" else None
    )
    insert_attempt(user["id"], exercise["id"], exercise["skill"], raw_answer, normalized, correct)
    card = review_card(user["id"], exercise["id"], correct)  # BR-07: después del intento
    log_event("exercise_attempted", user["id"], {
        "exercise_id": exercise["id"], "correct": correct,
    })
    context.user_data.pop("pending", None)

    level_up = level_for(user_xp(user["id"])) > level_for(xp_before)
    await maybe_send_voice(update, user["id"], correct, gap_before, level_up)

    text = build_feedback(exercise, correct, card)
    progress = daily_progress(user["id"])
    remaining = max(0, DAILY_GOAL - progress["total"])
    text += (
        f"\n\n📊 Hoy: {progress['total']}/{DAILY_GOAL} · "
        f"✅ {progress['correct']} · ❌ {progress['wrong']} · faltan {remaining}"
    )
    by_skill = {row["skill"]: row for row in skill_breakdown(user["id"], today=True)}
    own = by_skill.get(exercise["skill"], {"total": 0, "correct": 0, "wrong": 0})
    text += (
        f"\n📚 {exercise['skill']}: {own['total']} hoy "
        f"(✅ {own['correct']} / ❌ {own['wrong']})"
    )
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("Siguiente ➡️", callback_data=f"next:{exercise['skill']}")]
    ])
    message = update.callback_query.message if update.callback_query else update.message
    await message.reply_text(text, reply_markup=markup)


def config_help(user: dict[str, Any]) -> str:
    return (
        "Ajustes actuales:\n"
        f"· Zona horaria: {user['timezone']}\n"
        f"· Recordatorio: {user['reminder_time']} ({'on' if user['reminder_enabled'] else 'off'})\n"
        f"· Idioma objetivo: {user['target_language']}\n\n"
        "Cambiar:\n"
        "/config tz America/Bogota\n"
        "/config hora 07:00\n"
        "/config recordatorio on|off\n"
        "/config idioma ru|en"
    )


# --------------------------------------------------------------------------- handlers

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return
    user = ensure_user(update)
    await update.message.reply_text(
        f"Hola {user['first_name'] or ''}👋 soy TG Tutor.\n"
        f"Zona horaria: {user['timezone']} · objetivo: {user['target_language']}\n\n"
        "Elige qué quieres hacer:",
        reply_markup=menu_markup(),
    )
    if TEST_AUDIO:
        await send_test_audio(update)


async def config_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return
    args = context.args or []
    telegram_id = update.effective_user.id
    if not args:
        await update.message.reply_text(config_help(ensure_user(update)))
        return

    key, *rest = args
    value = " ".join(rest)
    try:
        if key == "tz" and value:
            ZoneInfo(value)
            user = update_user_settings(telegram_id, timezone=value)
        elif key == "hora" and re.match(r"^\d{2}:\d{2}$", value):
            user = update_user_settings(telegram_id, reminder_time=value)
        elif key == "recordatorio" and value in ("on", "off"):
            user = update_user_settings(telegram_id, reminder_enabled=value == "on")
        elif key == "idioma" and value in ("ru", "en"):
            user = update_user_settings(telegram_id, target_language=value)
        else:
            await update.message.reply_text("No entendí. Escribe /config para ver las opciones.")
            return
    except (ZoneInfoNotFoundError, ValueError):
        await update.message.reply_text("Valor inválido. Escribe /config para ver las opciones.")
        return
    await update.message.reply_text("✅ Guardado.\n\n" + config_help(user))


async def perfil_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return
    user = ensure_user(update)
    stats = profile_stats(user["id"])
    level = level_for(stats["xp_total"])
    lines = [
        f"👤 Perfil — Nivel {level} · {stats['xp_total']} XP",
        f"🔥 Racha: {stats['current_streak']} días (máx. {stats['longest_streak']})",
        f"📅 Días practicados: {stats['days_practiced']} · Ejercicios: {stats['total_attempts']}",
        f"✍️ Textos guardados: {stats['writing_count']}",
        "",
        "Por skill:",
    ]
    if stats["skills"]:
        for row in stats["skills"]:
            lines.append(f"· {row['skill']}: N{row['level']} ({row['xp']} XP)")
    else:
        lines.append("(aún sin XP: respondé ejercicios para empezar)")
    await update.message.reply_text("\n".join(lines))


async def escribir_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return
    task = pick_task()
    context.user_data["writing"] = task
    await update.message.reply_text(format_task(task))


async def practicar_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return
    await send_exercise(update, context)


async def progreso_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return
    user = ensure_user(update)
    progress = daily_progress(user["id"])
    remaining = max(0, DAILY_GOAL - progress["total"])
    await update.message.reply_text(
        f"📊 Progreso de hoy\n"
        f"Preguntas: {progress['total']}/{DAILY_GOAL} (faltan {remaining})\n"
        f"✅ Bien: {progress['correct']}\n"
        f"❌ Mal: {progress['wrong']}"
    )


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not is_private(update) or not is_allowed(update):
        await query.answer("Solo el administrador puede usar este bot.", show_alert=True)
        return
    await query.answer()
    data = query.data or ""
    kind, *parts = data.split(":")

    if kind == "menu" and parts[0] == "practicar":
        await send_exercise(update, context)
        return
    if kind == "menu" and parts[0] == "config":
        await query.edit_message_text(config_help(ensure_user(update)))
        return
    if kind == "next":
        await send_exercise(update, context, skill=parts[0] if parts else None)
        return

    if kind == "hint":
        pending = context.user_data.get("pending")
        if not pending or pending["exercise"]["id"] != parts[0]:
            await query.answer("Ese ejercicio ya expiró.", show_alert=True)
            return
        pending["hint_shown"] = True
        text, markup = format_exercise(pending["exercise"], show_hint=True)
        await query.edit_message_text(text, reply_markup=markup)
        return

    pending = context.user_data.get("pending")
    if not pending or pending["exercise"]["id"] != parts[0]:
        await query.answer("Ese ejercicio ya expiró, usa /practicar.", show_alert=True)
        return

    if kind == "ans":
        index = int(parts[1])
        if pending["exercise"]["tipo"] == "multiple_select":
            selected: set[int] = pending["selected"]
            if index in selected:
                selected.remove(index)
            else:
                selected.add(index)
            options = pending["exercise"]["payload"]["opciones"]
            chosen = ", ".join(options[i] for i in sorted(selected)) or "(ninguna)"
            text = pending["exercise"]["prompt"] + f"\n\nSeleccionadas: {chosen}"
            await query.edit_message_text(text, reply_markup=query.message.reply_markup)
            return
        await finish_answer(update, context, "option", str(index))
        return

    if kind == "done":
        await finish_answer(update, context, "done", "")
        return


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return

    task = context.user_data.get("writing")
    if task:
        user = ensure_user(update)
        text = update.message.text or ""
        lowered = text.lower()
        missing = [word for word in task["palabras"] if word.lower() not in lowered]
        count = len(text.split())
        meets = count >= task["min"] and not missing
        result = save_writing(
            user["id"], task["tema"], task["palabras"], task["min"], text,
            count, missing, meets, task["skill"],
        )
        context.user_data.pop("writing", None)
        history = writing_history(user["id"], 3)
        lines = [
            "✍️ Texto guardado ✅" if meets else "✍️ Texto guardado (con observaciones)",
            f"Palabras: {count}/{task['min']}",
            f"Palabras usadas: {len(task['palabras']) - len(missing)}/{len(task['palabras'])}",
        ]
        if missing:
            lines.append("Faltaron: " + ", ".join(missing))
        lines.append(f"ID de entrega: #{result['id']}")
        lines.append("Últimos textos: " + ", ".join(f"#{h['id']} ({h['word_count']} pal.)" for h in history))
        await update.message.reply_text("\n".join(lines))
        return

    if not context.user_data.get("pending"):
        return
    await finish_answer(update, context, "text", update.message.text or "")


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Evita el traceback enorme cuando Telegram devuelve un error (p. ej. Conflict)."""
    logger.warning("Telegram error: %s", context.error)


def build_app() -> Application:
    app = ApplicationBuilder().token(os.environ["TELEGRAM_BOT_TOKEN"]).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("config", config_command))
    app.add_handler(CommandHandler("practicar", practicar_command))
    app.add_handler(CommandHandler("progreso", progreso_command))
    app.add_handler(CommandHandler("perfil", perfil_command))
    app.add_handler(CommandHandler("escribir", escribir_command))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_error_handler(on_error)
    return app


# --------------------------------------------------------------------------- Render health/cron

class HealthHandler(BaseHTTPRequestHandler):
    """Health check de Render + disparador del cron (UC-001)."""

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        if self.path != "/cron/reminder":
            self.send_error(404)
            return
        expected = os.environ.get("CRON_SECRET")
        header = self.headers.get("Authorization", "")
        if not expected or header != f"Bearer {expected}":
            self._json(401, {"ok": False, "error": "unauthorized"})
            return
        self._json(200, {"ok": True, **send_daily_reminders()})

    def log_message(self, format: str, *args: object) -> None:
        pass


def serve_health() -> None:
    port = int(os.environ.get("PORT", "10000"))
    ThreadingHTTPServer(("0.0.0.0", port), HealthHandler).serve_forever()


def main() -> None:
    threading.Thread(target=serve_health, daemon=True).start()
    build_app().run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
