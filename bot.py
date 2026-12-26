"""Bot de Telegram: Fase 1 (UC-003, UC-005, UC-002) y Fase 2 (IA).

Comandos:
    /start              alta del usuario y menú
    /config             ver/cambiar ajustes
    /practicar          siguiente ejercicio
    /genderandplurals   serie de género y plural (fuera del pool de /practicar)
    /sufijos            alias de /prefijosysufijos
    /prefijosysufijos   serie de prefijos y sufijos (fuera del pool de /practicar)
    /oracionia          la IA da palabras y corrige la oración que compongas
    /vocabulary n       n palabras al azar del pool de vocabulario (con acento,
                        genero/tipo y opcion de ver traducciones)

Arrancar:
    uv run python bot.py
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import re
import threading
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import ai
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

from practice import (
    build_feedback,
    correct_answer,
    evaluate,
    format_exercise,
    select_exercise,
    select_standalone_exercise,
)
from reminder import send_daily_reminders
from writing import format_task, pick_task
from repositories import (
    active_voices,
    all_writings,
    assign_sentence_task,
    assign_writing,
    bump_series,
    clear_pending_exercise,
    clear_pending_sentence,
    clear_pending_writing,
    daily_progress,
    days_since_last_attempt,
    fetch_exercise,
    get_or_create_user,
    get_writing,
    insert_attempt,
    last_voice_sent_at,
    level_for,
    load_session,
    log_event,
    log_voice_sent,
    mastered_count,
    profile_stats,
    recent_accuracy,
    reset_series,
    review_card,
    save_session,
    save_writing,
    skill_breakdown,
    update_user_settings,
    user_xp,
    vocabulary_random,
    writing_history,
    writing_stats,
)

load_dotenv()

DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "20"))
GP_HEADER = (
    "🎯 Género y plural\n"
    "Palabra en ruso + significado. Elegí el género o escribí el plural.\n"
    "Podés parar cuando quieras con «Terminar»."
)
PREFIJOS_SUFIJOS_HEADER = (
    "🧩 Prefijos y sufijos\n"
    "Completá la palabra o elegí el prefijo/sufijo correcto según la pista.\n"
    "Podés parar cuando quieras con «Terminar»."
)
# Series con comando propio: skills del pool `en_practica = false` y su encabezado.
SERIES: dict[str, dict[str, Any]] = {
    "gp": {"skills": ("genero", "plural"), "header": GP_HEADER, "command": "/genderandplurals"},
    "prefijosysufijos": {
        "skills": ("prefijos", "sufijos"),
        "header": PREFIJOS_SUFIJOS_HEADER,
        "command": "/prefijosysufijos",
    },
}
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
        [InlineKeyboardButton("🎯 Género y plural", callback_data="menu:genero_plural")],
        [InlineKeyboardButton("🧩 Prefijos y sufijos", callback_data="menu:prefijosysufijos")],
        [InlineKeyboardButton("🧠 Oración con IA", callback_data="menu:oracionia")],
        [InlineKeyboardButton("✍️ Escribir", callback_data="menu:escribir")],
        [InlineKeyboardButton("📝 Mis textos", callback_data="menu:textos")],
        [InlineKeyboardButton("⚙️ Config", callback_data="menu:config")],
    ])


async def send_exercise(update: Update, context: ContextTypes.DEFAULT_TYPE, skill: str | None = None) -> None:
    user = ensure_user(update)
    progress = daily_progress(user["id"])
    if progress["total"] >= DAILY_LIMIT:
        text = (
            f"✅ Ya practicaste suficiente por hoy "
            f"({progress['total']}/{DAILY_LIMIT}). Descansa ❤️\n\n"
            f"🎯 Puntaje de la práctica: "
            f"{score_text(progress['correct'], progress['total'])}\n"
            f"{day_summary_text(user['id'])}"
        )
        if update.callback_query:
            await update.callback_query.edit_message_text(text)
        else:
            await update.message.reply_text(text)
        return
    exercise = select_exercise(user["id"], skill=skill, lang=user["target_language"])
    if exercise is None:
        text = "No hay ejercicios disponibles para ese idioma/skill."
        markup = None
    else:
        text, markup = format_exercise(exercise)
        remember_pending(context, user["id"], exercise, mode="practice")
        log_event("exercise_sent", user["id"], {
            "exercise_id": exercise["id"], "type": exercise["tipo"], "skill": exercise["skill"],
        })

    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=markup)
    else:
        await update.message.reply_text(text, reply_markup=markup)


def score_text(correct: int, total: int) -> str:
    pct = round(100 * correct / total) if total else 0
    return f"{correct}/{total} ({pct}%)"


def day_summary_text(user_id: int) -> str:
    today = daily_progress(user_id, en_practica=None)
    return (
        f"📅 Hoy: {today['total']} respuestas · ✅ {today['correct']} · "
        f"❌ {today['wrong']} · 🎯 {score_text(today['correct'], today['total'])}"
    )


VOCAB_MAX = 50


def _tipo_label(tipo: str, genero: str | None) -> str:
    """Etiqueta legible del tipo de palabra (género solo para sustantivos)."""
    if tipo == "sustantivo":
        return f"sustantivo, {genero}"
    if tipo == "verbo":
        return "verbo (infinitivo)"
    if tipo == "adjetivo":
        return "adjetivo (masc. sing.)"
    return tipo


def build_vocab_text(words: list[dict[str, Any]], show_translation: bool = False) -> str:
    """Formatea el listado de palabras del pool de /vocabulary."""
    lines: list[str] = []
    for i, w in enumerate(words, start=1):
        tipo = _tipo_label(w["tipo"], w.get("genero"))
        parte = f"{i}. {w['palabra']} ({tipo}) — {w['pronunciacion']}"
        if show_translation:
            parte += f" — {w['traduccion']}"
        lines.append(parte)
    return "\n".join(lines)


def restore_pending(
    update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int | None = None,
) -> tuple[dict[str, Any] | None, bool]:
    """Devuelve el ejercicio en curso y si hubo que recuperarlo de la BD.

    La caché en `context.user_data` es sólo un atajo: la sesión real vive en
    `practice_sessions`, así un reinicio de Render no pierde el ejercicio.
    """
    cached = context.user_data.get("pending")
    if isinstance(cached, dict) and cached.get("exercise"):
        return cached, False
    if user_id is None:
        user_id = ensure_user(update)["id"]
    session = load_session(user_id)
    exercise_id = session["pending_exercise_id"]
    if not exercise_id:
        return None, False
    exercise = fetch_exercise(exercise_id)
    if exercise is None or not exercise["activo"]:
        clear_pending_exercise(user_id)
        return None, False
    pending = {
        "exercise": exercise,
        "selected": set(session["selected"] or []),
        "mode": session["mode"],
        "hint_shown": session["hint_shown"],
    }
    context.user_data["pending"] = pending
    return pending, True


def remember_pending(
    context: ContextTypes.DEFAULT_TYPE, user_id: int, exercise: dict[str, Any],
    mode: str, selected: set[int] | None = None, hint_shown: bool = False,
) -> dict[str, Any]:
    selected = set(selected or set())
    save_session(
        user_id,
        mode=mode,
        pending_exercise_id=exercise["id"],
        selected=sorted(selected),
        hint_shown=hint_shown,
    )
    pending = {
        "exercise": exercise,
        "selected": selected,
        "mode": mode,
        "hint_shown": hint_shown,
    }
    context.user_data["pending"] = pending
    return pending


def forget_pending(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> None:
    clear_pending_exercise(user_id)
    context.user_data.pop("pending", None)


def series_state(user_id: int) -> dict[str, int]:
    """Contadores de la serie activa (/genderandplurals o /sufijos), persistidos en BD."""
    session = load_session(user_id)
    return {"correct": session["gp_correct"], "wrong": session["gp_wrong"]}


def series_progress_text(user: dict[str, Any], session: dict[str, int]) -> str:
    answered = session["correct"] + session["wrong"]
    return (
        f"📊 Sesión: ✅ {session['correct']} · ❌ {session['wrong']} · "
        f"🎯 {score_text(session['correct'], answered)}\n"
        f"{day_summary_text(user['id'])}"
    )


def series_feedback_text(exercise: dict[str, Any], correct: bool) -> str:
    payload = exercise["payload"] or {}
    lines = ["✅ Correcto" if correct else "❌ Incorrecto"]
    if not correct:
        lines.append(f"Respuesta: {correct_answer(payload)}")
    if payload.get("explicacion"):
        lines.append(payload["explicacion"])
    return "\n".join(lines)


async def send_series_exercise(
    update: Update, context: ContextTypes.DEFAULT_TYPE, series_key: str,
    header: str | None = None,
) -> None:
    """Siguiente ejercicio de la serie, sin repetir los ya vistos hoy."""
    series = SERIES[series_key]
    user = ensure_user(update)
    # Si se cambia de serie (género/plural ↔ sufijos), los contadores arrancan de cero.
    if load_session(user["id"])["mode"] != series_key:
        reset_series(user["id"])
    exercise = select_standalone_exercise(
        user["id"], series["skills"], lang=user["target_language"],
    )
    if exercise is None:
        await send_series_finished(update, context, user, series_key)
        return

    text, markup = format_exercise(exercise)
    if header:
        text = f"{header}\n\n{text}"
    stop_row = [InlineKeyboardButton("Terminar ⏹", callback_data=f"{series_key}:end")]
    rows = list(markup.inline_keyboard) if markup else []
    markup = InlineKeyboardMarkup([*rows, stop_row])
    remember_pending(context, user["id"], exercise, mode=series_key)
    log_event("exercise_sent", user["id"], {
        "exercise_id": exercise["id"], "type": exercise["tipo"],
        "skill": exercise["skill"], "mode": series_key,
    })
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=markup)
    else:
        await update.message.reply_text(text, reply_markup=markup)


async def send_series_finished(
    update: Update, context: ContextTypes.DEFAULT_TYPE, user: dict[str, Any],
    series_key: str,
) -> None:
    """Todos los ejercicios de la serie ya vistos en el día local."""
    session = series_state(user["id"])
    answered = session["correct"] + session["wrong"]
    lines = ["🎉 ¡Wow! Has terminado todos los ejercicios de hoy.", ""]
    if answered:
        lines.append(
            f"Resumen de la sesión: ✅ {session['correct']} · ❌ {session['wrong']} · "
            f"🎯 {score_text(session['correct'], answered)}"
        )
    lines.append(day_summary_text(user["id"]))
    lines += ["", "Regresa mañana para seguir practicando. ❤️"]
    text = "\n".join(lines)
    forget_pending(context, user["id"])
    reset_series(user["id"])
    log_event(f"{series_key}_finished", user["id"], {
        "correct": session["correct"], "wrong": session["wrong"],
    })
    if update.callback_query:
        await update.callback_query.edit_message_text(text)
    else:
        await update.message.reply_text(text)


async def end_series_session(
    update: Update, context: ContextTypes.DEFAULT_TYPE, series_key: str,
) -> None:
    """El usuario tocó «Terminar»: cierra la serie con su resumen."""
    series = SERIES[series_key]
    user = ensure_user(update)
    session = series_state(user["id"])
    answered = session["correct"] + session["wrong"]
    forget_pending(context, user["id"])
    reset_series(user["id"])
    text = (
        "👋 Sesión terminada.\n\n"
        f"Resumen: ✅ {session['correct']} · ❌ {session['wrong']} · "
        f"🎯 {score_text(session['correct'], answered)}\n"
        f"{day_summary_text(user['id'])}\n\n"
        f"Cuando quieras: {series['command']}"
    )
    log_event(f"{series_key}_session_ended", user["id"], {
        "correct": session["correct"], "wrong": session["wrong"],
    })
    if update.callback_query:
        await update.callback_query.edit_message_text(text)
    else:
        await update.message.reply_text(text)


async def finish_answer(
    update: Update, context: ContextTypes.DEFAULT_TYPE, kind: str, raw: str,
    pending: dict[str, Any] | None = None, restored: bool = False,
) -> None:
    user = ensure_user(update)
    if pending is None:
        pending, restored = restore_pending(update, context, user["id"])
    if not pending:
        return
    exercise = pending["exercise"]
    series_key = pending.get("mode")
    standalone = series_key in SERIES
    gap_before = days_since_last_attempt(user["id"])
    xp_before = user["xp_total"]

    grade = None
    if exercise["tipo"] == "ai_free_text":
        grade = await asyncio.to_thread(
            ai.grade_free_text, exercise["prompt"], raw, exercise["lang"]
        )
        correct = bool(grade and grade["correct"])
        raw_answer, normalized = raw, None
        if grade:
            log_event("ai_graded", user["id"], {
                "exercise_id": exercise["id"], "correct": correct,
                "score": grade.get("score"),
            })
    else:
        correct, raw_answer, normalized = evaluate(
            exercise, raw, kind, selected=pending.get("selected") if kind == "done" else None
        )
    insert_attempt(user["id"], exercise["id"], exercise["skill"], raw_answer, normalized, correct)
    # Si la IA no pudo corregir, no penalizamos la tarjeta.
    if exercise["tipo"] == "ai_free_text" and grade is None:
        card = None
    else:
        card = review_card(user["id"], exercise["id"], correct)  # BR-07: después del intento
    log_event("exercise_attempted", user["id"], {
        "exercise_id": exercise["id"], "correct": correct,
    })
    forget_pending(context, user["id"])

    level_up = level_for(user_xp(user["id"])) > level_for(xp_before)
    xp_after = user_xp(user["id"])
    level_before = level_for(xp_before)
    level_now = level_for(xp_after)
    if xp_after > xp_before:
        log_event("xp_awarded", user["id"], {
            "amount": xp_after - xp_before, "skill": exercise["skill"],
        })
    if level_now > level_before:
        log_event("level_up", user["id"], {
            "from": level_before, "to": level_now, "skill": exercise["skill"],
        })
    await maybe_send_voice(update, user["id"], correct, gap_before, level_up)

    # Si el reinicio borró la caché, mostramos de nuevo qué se estaba respondiendo.
    prefix = (
        f"📝 Recordá el ejercicio:\n{exercise['prompt']}\n\n"
        if restored else ""
    )

    # --- comando propio: serie con sesión (sin tope diario) ---
    if standalone:
        bump_series(user["id"], correct)
        session = series_state(user["id"])
        text = prefix + series_feedback_text(exercise, correct)
        if level_now > level_before:
            text = f"⬆️ ¡Subiste a nivel {level_now}!\n\n" + text
        text += "\n\n" + series_progress_text(user, session)
        markup = InlineKeyboardMarkup([[
            InlineKeyboardButton("Siguiente ➡️", callback_data=f"{series_key}:next"),
            InlineKeyboardButton("Terminar ⏹", callback_data=f"{series_key}:end"),
        ]])
        message = update.callback_query.message if update.callback_query else update.message
        await message.reply_text(text, reply_markup=markup)
        return

    if grade is not None:
        parts = ["✅ Correcto" if correct else "❌ A revisar"]
        if grade.get("score") is not None:
            parts.append(f"IA: {grade['score']}/100")
        if grade.get("feedback"):
            parts.append(grade["feedback"])
        if grade.get("corrected"):
            parts.append(f"✍️ {grade['corrected']}")
        text = "\n\n".join(parts)
    elif exercise["tipo"] == "ai_free_text":
        text = "⚠️ No se pudo corregir con IA ahora. Tu texto se guardó; probá de nuevo."
    else:
        text = build_feedback(exercise, correct, card)
    text = prefix + text
    if level_now > level_before:
        text = f"⬆️ ¡Subiste a nivel {level_now}!\n\n" + text
    progress = daily_progress(user["id"])
    remaining = max(0, DAILY_LIMIT - progress["total"])
    text += "\n\n" + day_summary_text(user["id"])
    text += (
        f"\n📈 Práctica: {progress['total']}/{DAILY_LIMIT} · faltan {remaining}"
    )
    by_skill = {row["skill"]: row for row in skill_breakdown(user["id"], today=True)}
    own = by_skill.get(exercise["skill"], {"total": 0, "correct": 0, "wrong": 0})
    text += (
        f"\n📚 {exercise['skill']}: {own['total']} hoy "
        f"(✅ {own['correct']} / ❌ {own['wrong']})"
    )
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("Siguiente ➡️", callback_data="next")]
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
    prev_xp = 100 * (level - 1) * level // 2
    next_xp = 100 * level * (level + 1) // 2
    faltan = max(0, next_xp - stats["xp_total"])
    span = max(1, next_xp - prev_xp)
    filled = min(10, max(0, int(10 * (stats["xp_total"] - prev_xp) / span)))
    bar = "█" * filled + "░" * (10 - filled)
    lines = [
        f"👤 Perfil — Nivel {level} · {stats['xp_total']} XP",
        f"{bar} faltan {faltan} XP para N{level + 1}",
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

    wstats = writing_stats(user["id"])
    lines += ["", "✍️ Escritura:"]
    if wstats["total"]:
        trend = " → ".join(str(r["word_count"]) for r in reversed(wstats["recent"]))
        lines.append(
            f"· Textos: {wstats['total']} (semanal: {wstats['weekly']}) · "
            f"promedio {wstats['avg_words']} pal. · máx {wstats['max_words']}"
        )
        lines.append(f"· Cumplen el mínimo: {wstats['meets']}/{wstats['total']}")
        if trend:
            lines.append(f"· Últimas (más antiguo → más nuevo): {trend}")
    else:
        lines.append("(todavía sin textos: escribí uno con /escribir)")
    await update.message.reply_text("\n".join(lines))
    log_event("profile_viewed", user["id"], {})


async def escribir_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return
    user = ensure_user(update)
    task = pick_task()
    assign_writing(user["id"], task, "free")
    await update.effective_message.reply_text(format_task(task, source="free"))


async def texto_ai_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Pide a la IA un tema de escritura; luego corrige lo que escribas."""
    if not is_private(update) or not is_allowed(update):
        return
    user = ensure_user(update)
    task = ai.suggest_writing_task(user["target_language"])
    if not task:
        await update.effective_message.reply_text(
            "⚠️ No se pudo generar la tarea con IA ahora. Probá de nuevo en un momento."
        )
        return
    assign_writing(user["id"], task, "ai")
    await update.effective_message.reply_text(format_task(task, source="ai"))


def format_sentence_task(task: dict[str, Any]) -> str:
    lines = [
        "🧠 Oración con IA",
        "",
        "Formá UNA oración en ruso que use todas estas palabras:",
        "",
    ]
    for word, meaning in zip(task["palabras"], task.get("significados") or []):
        lines.append(f"• {word}" + (f" ({meaning})" if meaning else ""))
    if task.get("consigna"):
        lines += ["", task["consigna"]]
    if task.get("pista"):
        lines += ["", f"💡 {task['pista']}"]
    lines += [
        "",
        "Respondé con tu oración; podés cambiar la forma de las palabras "
        "(caso, número, tiempo). La IA te corrige y te da sugerencias.",
    ]
    return "\n".join(lines)


def format_sentence_feedback(grade: dict[str, Any]) -> str:
    lines = ["✅ ¡Bien!" if grade["correct"] else "❌ A revisar"]
    if grade.get("score") is not None:
        lines.append(f"IA: {grade['score']}/100")
    if not grade.get("usa_todas", True):
        lines.append("⚠️ No usaste todas las palabras obligatorias.")
    if grade.get("feedback"):
        lines.append(grade["feedback"])
    if grade.get("corrected"):
        lines.append(f"✍️ {grade['corrected']}")
    sugerencias = grade.get("sugerencias") or []
    if sugerencias:
        lines.append("💡 Sugerencias:")
        lines += [f"• {s}" for s in sugerencias]
    return "\n".join(lines)


async def oracionia_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """La IA da unas palabras; el usuario arma una oración y la IA la corrige."""
    if not is_private(update) or not is_allowed(update):
        return
    user = ensure_user(update)
    nivel = level_for(user["xp_total"])
    task = await asyncio.to_thread(
        ai.suggest_sentence_task, user["target_language"], nivel
    )
    if not task:
        await update.effective_message.reply_text(
            "⚠️ No se pudo generar el ejercicio con IA ahora. Probá de nuevo en un momento."
        )
        return
    assign_sentence_task(user["id"], task)
    log_event("ai_sentence_task_sent", user["id"], {"palabras": task["palabras"]})
    await update.effective_message.reply_text(format_sentence_task(task))


async def textos_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return
    user = ensure_user(update)
    history = writing_history(user["id"], 10)
    if not history:
        await update.effective_message.reply_text(
            "Todavía no guardaste ningún texto. Escribí uno con /escribir."
        )
        return
    lines = ["📝 Tus últimos textos:", ""]
    for row in history:
        flag = "✅" if row["meets_min"] else "⚠️"
        lines.append(
            f"{flag} #{row['id']} · {row['word_count']} pal. · {row['created_at']:%Y-%m-%d}"
        )
    lines.append("\nTocá un botón para leer uno completo.")
    buttons = [
        [InlineKeyboardButton(f"#{row['id']} ({row['word_count']} pal.)", callback_data=f"text:view:{row['id']}")]
        for row in history
    ]
    buttons.append([InlineKeyboardButton("📤 Exportar todo", callback_data="text:export")])
    await update.effective_message.reply_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(buttons))


async def practicar_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return
    await send_exercise(update, context)


async def genderandplurals_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Serie de género y plural con palabras nuevas (fuera del pool de /practicar)."""
    if not is_private(update) or not is_allowed(update):
        return
    reset_series(ensure_user(update)["id"])
    await send_series_exercise(update, context, "gp", header=GP_HEADER)


async def prefijosysufijos_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Serie de prefijos y sufijos (fuera del pool de /practicar)."""
    if not is_private(update) or not is_allowed(update):
        return
    reset_series(ensure_user(update)["id"])
    await send_series_exercise(
        update, context, "prefijosysufijos", header=PREFIJOS_SUFIJOS_HEADER,
    )


async def progreso_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return
    user = ensure_user(update)
    progress = daily_progress(user["id"])
    remaining = max(0, DAILY_LIMIT - progress["total"])
    cap = " (alcanzado ✅)" if progress["total"] >= DAILY_LIMIT else ""
    await update.message.reply_text(
        f"📊 Progreso de hoy\n"
        f"Práctica: {progress['total']}/{DAILY_LIMIT} (faltan {remaining}){cap}\n"
        f"✅ Bien: {progress['correct']}\n"
        f"❌ Mal: {progress['wrong']}\n"
        f"🎯 Puntaje práctica: {score_text(progress['correct'], progress['total'])}\n"
        f"{day_summary_text(user['id'])}\n"
        f"🏆 Dominados: {mastered_count(user['id'])}"
    )


async def vocabulary_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/vocabulary n: muestra n palabras al azar del pool, con opción de ver traducciones."""
    if not is_private(update) or not is_allowed(update):
        return
    args = context.args or []
    if not args:
        await update.message.reply_text(
            f"Uso: /vocabulary <n> (ej: /vocabulary 20). Máximo {VOCAB_MAX}."
        )
        return
    try:
        n = int(args[0])
    except ValueError:
        await update.message.reply_text("Número inválido. Ejemplo: /vocabulary 20")
        return
    if n < 1 or n > VOCAB_MAX:
        await update.message.reply_text(f"El número debe estar entre 1 y {VOCAB_MAX}.")
        return
    user = ensure_user(update)
    words = vocabulary_random(n)
    if not words:
        await update.message.reply_text(
            "El pool de vocabulario está vacío. Pide al administrador que lo cargue."
        )
        return
    context.user_data[f"vocab_{user['id']}"] = words
    text = build_vocab_text(words, show_translation=False)
    markup = InlineKeyboardMarkup([[
        InlineKeyboardButton("🔤 Mostrar traducciones", callback_data=f"vocab:translations:{user['id']}"),
    ]])
    await update.message.reply_text(text, reply_markup=markup)


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not is_private(update) or not is_allowed(update):
        await query.answer("Solo el administrador puede usar este bot.", show_alert=True)
        return
    await query.answer()
    data = query.data or ""
    kind, *parts = data.split(":")
    user = ensure_user(update)

    if kind == "vocab" and parts and parts[0] == "translations":
        target_user_id = int(parts[1])
        words = context.user_data.get(f"vocab_{target_user_id}")
        if not words:
            await query.answer(
                "La selección expiró. Volvé a ejecutar /vocabulary.", show_alert=True
            )
            return
        text = build_vocab_text(words, show_translation=True)
        await query.edit_message_text(text)
        return

    if kind == "menu" and parts[0] == "practicar":
        await send_exercise(update, context)
        return
    if kind == "menu" and parts[0] == "genero_plural":
        reset_series(user["id"])
        await send_series_exercise(update, context, "gp", header=GP_HEADER)
        return
    if kind == "menu" and parts[0] in ("prefijosysufijos", "sufijos"):
        reset_series(user["id"])
        await send_series_exercise(
            update, context, "prefijosysufijos", header=PREFIJOS_SUFIJOS_HEADER,
        )
        return
    if kind == "menu" and parts[0] == "oracionia":
        await oracionia_command(update, context)
        return
    if kind == "menu" and parts[0] == "config":
        await query.edit_message_text(config_help(ensure_user(update)))
        return
    if kind == "menu" and parts[0] == "escribir":
        await escribir_command(update, context)
        return
    if kind == "menu" and parts[0] == "textos":
        await textos_command(update, context)
        return
    if kind == "text" and parts[0] == "view":
        user = ensure_user(update)
        row = get_writing(user["id"], int(parts[1]))
        if not row:
            await query.answer("Ese texto no existe.", show_alert=True)
            return
        flag = "✅ cumple el mínimo" if row["meets_min"] else "⚠️ con observaciones"
        body = (
            f"📝 Texto #{row['id']} · {row['created_at']:%Y-%m-%d} · {row['source']}\n"
            f"Tema: {row['prompt']}\n"
            f"Palabras: {row['word_count']}/{row['min_words']} · {flag}\n\n"
            f"{row['text']}"
        )
        await query.message.reply_text(body)
        return
    if kind == "text" and parts[0] == "export":
        user = ensure_user(update)
        rows = all_writings(user["id"])
        if not rows:
            await query.answer("No hay textos para exportar.", show_alert=True)
            return
        out: list[str] = []
        for r in rows:
            out.append(f"#{r['id']} · {r['created_at']:%Y-%m-%d} · {r['word_count']} pal. · {r['source']}")
            out.append(f"Tema: {r['prompt']}")
            out.append(r["text"])
            out.append("")
        payload = "\n".join(out).encode("utf-8")
        await query.message.reply_document(
            InputFile(BytesIO(payload), filename="mis_textos.txt"),
            caption=f"📤 {len(rows)} textos exportados.",
        )
        return
    if kind == "next":
        await send_exercise(update, context, skill=parts[0] if parts else None)
        return

    if kind in SERIES and parts and parts[0] == "next":
        await send_series_exercise(update, context, kind)
        return
    if kind in SERIES and parts and parts[0] == "end":
        await end_series_session(update, context, kind)
        return

    if kind == "hint":
        pending, _ = restore_pending(update, context, user["id"])
        if not pending or pending["exercise"]["id"] != parts[0]:
            await query.answer("Ese ejercicio ya expiró.", show_alert=True)
            return
        pending["hint_shown"] = True
        save_session(user["id"], hint_shown=True)
        text, markup = format_exercise(pending["exercise"], show_hint=True)
        mode = pending.get("mode")
        if mode in SERIES:
            rows = list(markup.inline_keyboard) if markup else []
            markup = InlineKeyboardMarkup([
                *rows, [InlineKeyboardButton("Terminar ⏹", callback_data=f"{mode}:end")]
            ])
        await query.edit_message_text(text, reply_markup=markup)
        return

    pending, restored = restore_pending(update, context, user["id"])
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
            save_session(user["id"], selected=sorted(selected))
            options = pending["exercise"]["payload"]["opciones"]
            chosen = ", ".join(options[i] for i in sorted(selected)) or "(ninguna)"
            text = pending["exercise"]["prompt"] + f"\n\nSeleccionadas: {chosen}"
            await query.edit_message_text(text, reply_markup=query.message.reply_markup)
            return
        await finish_answer(update, context, "option", str(index), pending, restored)
        return

    if kind == "done":
        await finish_answer(update, context, "done", "", pending, restored)
        return


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private(update) or not is_allowed(update):
        return

    user = ensure_user(update)
    # Un ejercicio de texto libre en curso tiene prioridad sobre una tarea de escritura
    # pendiente: si no, la respuesta se guardaría como redacción y no se evaluaría.
    pending, restored = restore_pending(update, context, user["id"])
    if pending and pending["exercise"]["tipo"] in ("fill_blank", "free_text", "ai_free_text"):
        await finish_answer(
            update, context, "text", update.message.text or "", pending, restored,
        )
        return

    sentence = user.get("pending_sentence")
    if sentence:
        answer = (update.message.text or "").strip()
        grade = await asyncio.to_thread(
            ai.grade_sentence, sentence["palabras"], answer, user["target_language"]
        )
        if grade is None:
            await update.message.reply_text(
                "⚠️ No se pudo corregir la oración con IA ahora. "
                "Probá de nuevo en un momento o empezá otra con /oracionia."
            )
            return
        clear_pending_sentence(user["id"])
        log_event("ai_sentence_graded", user["id"], {
            "correct": bool(grade["correct"]), "score": grade.get("score"),
            "words": sentence["palabras"],
        })
        await update.message.reply_text(format_sentence_feedback(grade))
        return

    task = user.get("pending_writing")
    if task:
        text = update.message.text or ""
        lowered = text.lower()
        missing = [word for word in task["palabras"] if word.lower() not in lowered]
        count = len(text.split())
        structural_ok = count >= task["min"] and not missing
        source = task.get("source", "free")

        ai_grade = None
        if source == "ai":
            ai_grade = await asyncio.to_thread(
                ai.grade_free_text, task["tema"], text, user["target_language"]
            )
        meets = structural_ok and (ai_grade is None or bool(ai_grade.get("correct")))

        ai_score = None
        if ai_grade and ai_grade.get("score") is not None:
            try:
                ai_score = int(ai_grade["score"])
            except (TypeError, ValueError):
                ai_score = None

        result = save_writing(
            user["id"], task["tema"], task["palabras"], task["min"], text,
            count, missing, meets, task["skill"], source=source,
            ai_score=ai_score,
            ai_feedback=ai_grade.get("feedback") if ai_grade else None,
            ai_corrected=ai_grade.get("corrected") if ai_grade else None,
        )
        clear_pending_writing(user["id"])
        history = writing_history(user["id"], 3)
        lines = [
            "✍️ Texto guardado ✅" if meets else "✍️ Texto guardado (con observaciones)",
            f"Palabras: {count}/{task['min']}",
            f"Palabras usadas: {len(task['palabras']) - len(missing)}/{len(task['palabras'])}",
        ]
        if missing:
            lines.append("Faltaron: " + ", ".join(missing))
        if ai_grade:
            if ai_score is not None:
                lines.append(f"IA: {ai_score}/100")
            if ai_grade.get("feedback"):
                lines.append(ai_grade["feedback"])
            if ai_grade.get("corrected"):
                lines.append(f"✍️ {ai_grade['corrected']}")
        elif source == "ai":
            lines.append("⚠️ No se pudo corregir con IA ahora; el texto quedó guardado.")
        lines.append(f"ID de entrega: #{result['id']}")
        lines.append("Últimos textos: " + ", ".join(f"#{h['id']} ({h['word_count']} pal.)" for h in history))
        await update.message.reply_text("\n".join(lines))
        return


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Evita el traceback enorme cuando Telegram devuelve un error (p. ej. Conflict)."""
    logger.warning("Telegram error: %s", context.error)


def build_app() -> Application:
    app = ApplicationBuilder().token(os.environ["TELEGRAM_BOT_TOKEN"]).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("config", config_command))
    app.add_handler(CommandHandler("practicar", practicar_command))
    app.add_handler(CommandHandler("genderandplurals", genderandplurals_command))
    app.add_handler(CommandHandler("prefijosysufijos", prefijosysufijos_command))
    # Alias: el comando nació como /sufijos y ahora cubre prefijos y sufijos.
    app.add_handler(CommandHandler("sufijos", prefijosysufijos_command))
    app.add_handler(CommandHandler("progreso", progreso_command))
    app.add_handler(CommandHandler("vocabulary", vocabulary_command))
    app.add_handler(CommandHandler("perfil", perfil_command))
    app.add_handler(CommandHandler("escribir", escribir_command))
    app.add_handler(CommandHandler("textoia", texto_ai_command))
    app.add_handler(CommandHandler("oracionia", oracionia_command))
    app.add_handler(CommandHandler("textos", textos_command))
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

    def _reminder(self) -> None:
        expected = os.environ.get("CRON_SECRET")
        header = self.headers.get("Authorization", "")
        if not expected or header != f"Bearer {expected}":
            self._json(401, {"ok": False, "error": "unauthorized"})
            return
        # Endpoint manual (workflow reminder.yml / curl con CRON_SECRET):
        # fuerza el envío. El programado corre en el runner de GitHub
        # Actions (scripts/remind.py) y sí respeta la ventana local.
        self._json(200, {"ok": True, **send_daily_reminders(force=True)})

    def do_GET(self) -> None:
        if self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        elif self.path == "/cron/reminder":
            # Render free retiene el GET durante el cold start y lo ejecuta
            # cuando la instancia está lista; el POST se corta antes de
            # despertarla. El cron usa GET para que un solo request baste.
            self._reminder()
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        if self.path != "/cron/reminder":
            self.send_error(404)
            return
        self._reminder()

    def log_message(self, format: str, *args: object) -> None:
        pass


def serve_health() -> None:
    port = int(os.environ.get("PORT", "10000"))
    ThreadingHTTPServer(("0.0.0.0", port), HealthHandler).serve_forever()


def main() -> None:
    threading.Thread(target=serve_health, daemon=True).start()
    # No descartar updates pendientes: si Render se durmió y el usuario respondió
    # mientras tanto, Telegram los entrega al despertar y la sesión en BD permite
    # evaluarlos en vez de perder la respuesta.
    build_app().run_polling(drop_pending_updates=False)


if __name__ == "__main__":
    main()
