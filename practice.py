"""Selección, presentación y evaluación de ejercicios (UC-005)."""

from __future__ import annotations

from typing import Any

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from normalize import DEFAULT_OPS, normalize
from repositories import attempted_today_ids, due_exercise_ids, fetch_exercises, seen_exercise_ids

SKILLS = ("conjugacion", "casos", "verbos", "vocabulario", "oraciones")
STANDALONE_SKILLS = ("genero", "plural")


def select_exercise(user_id: int, skill: str | None = None, lang: str = "ru") -> dict[str, Any] | None:
    """Due cards primero (UC-002 BR-04), sin repetir lo ya respondido hoy."""
    attempted = attempted_today_ids(user_id)
    due = fetch_exercises(ids=due_exercise_ids(user_id), lang=lang)
    for exercise in due:
        if exercise["id"] not in attempted:
            return exercise

    active = fetch_exercises(skill=skill, lang=lang)
    seen = seen_exercise_ids(user_id)
    for exercise in active:
        if exercise["id"] not in attempted and exercise["id"] not in seen:
            return exercise
    for exercise in active:
        if exercise["id"] not in attempted:
            return exercise
    return None


def select_standalone_exercise(user_id: int, lang: str = "ru") -> dict[str, Any] | None:
    """Ejercicios de comandos propios (género/plural), nunca del pool de /practicar.

    Prioriza los que el usuario todavía no vio, y no repite ninguno en el día local.
    """
    attempted = attempted_today_ids(user_id)
    active = fetch_exercises(skills=STANDALONE_SKILLS, lang=lang, en_practica=False)
    seen = seen_exercise_ids(user_id)
    for exercise in active:
        if exercise["id"] not in attempted and exercise["id"] not in seen:
            return exercise
    for exercise in active:
        if exercise["id"] not in attempted:
            return exercise
    return None


def format_exercise(
    exercise: dict[str, Any], show_hint: bool = False,
) -> tuple[str, InlineKeyboardMarkup | None]:
    payload = exercise["payload"] or {}
    text = exercise["prompt"]
    if show_hint and payload.get("pista"):
        text += f"\n\n💡 {payload['pista']}"

    def hint_row() -> list[InlineKeyboardButton]:
        if payload.get("pista") and not show_hint:
            return [InlineKeyboardButton("💡 Pista", callback_data=f"hint:{exercise['id']}")]
        return []

    tipo = exercise["tipo"]
    if tipo in ("multiple_choice", "multiple_select"):
        buttons = [
            [InlineKeyboardButton(opt, callback_data=f"ans:{exercise['id']}:{i}")]
            for i, opt in enumerate(payload["opciones"])
        ]
        if tipo == "multiple_select":
            buttons.append([InlineKeyboardButton("✅ Listo", callback_data=f"done:{exercise['id']}")])
        if hint_row():
            buttons.append(hint_row())
        return text, InlineKeyboardMarkup(buttons)

    if tipo == "ai_free_text":
        text += "\n\n Respondé con tus propias palabras; lo corrige la IA."
        markup = InlineKeyboardMarkup([hint_row()]) if hint_row() else None
        return text, markup

    if tipo in ("fill_blank", "free_text"):
        text += "\n\n Respondé escribiendo tu respuesta."
        markup = InlineKeyboardMarkup([hint_row()]) if hint_row() else None
        return text, markup
    return text, None


def correct_answer(payload: dict[str, Any]) -> str:
    if payload.get("correctas"):
        return ", ".join(payload["correctas"])
    if payload.get("respuestas"):
        return " / ".join(payload["respuestas"])
    return "(sin respuesta configurada)"


def _correct_answer(payload: dict[str, Any]) -> str:
    return correct_answer(payload)


def evaluate(
    exercise: dict[str, Any], raw: str, kind: str, selected: set[int] | None = None,
) -> tuple[bool, str, str | None]:
    """Devuelve (correct, raw_answer, normalized_answer)."""
    payload = exercise["payload"] or {}
    tipo = exercise["tipo"]
    ops = payload.get("normalizar", list(DEFAULT_OPS) + ["yo_to_e"])

    if tipo == "multiple_choice" and kind == "option":
        idx = int(raw)
        option = payload["opciones"][idx]
        return option in payload["correctas"], option, None

    if tipo == "multiple_select" and kind == "done":
        chosen = [payload["opciones"][i] for i in sorted(selected or set())]
        return set(chosen) == set(payload["correctas"]), ", ".join(chosen), None

    if tipo in ("fill_blank", "free_text") and kind == "text":
        normalized = normalize(raw, ops)
        variants = [normalize(v, ops) for v in payload.get("respuestas", [])]
        return normalized in variants, raw, normalized

    raise ValueError(f"Respuesta '{kind}' no válida para tipo '{tipo}'")


def build_feedback(exercise: dict[str, Any], correct: bool, card: dict[str, Any]) -> str:
    payload = exercise["payload"] or {}
    head = "✅ Correcto" if correct else "❌ Incorrecto"
    lines = [head]
    if not correct:
        lines.append(f"Respuesta: {_correct_answer(payload)}")
    if payload.get("explicacion"):
        lines.append(payload["explicacion"])
    lines.append(
        f"Tarjeta: {card['state']} · intervalo {card['interval_days']} d · "
        f"ease {card['ease_factor']}"
    )
    return "\n\n".join(lines)
