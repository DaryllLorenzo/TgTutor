"""Selección, presentación y evaluación de ejercicios (UC-005)."""

from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import Any

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from normalize import DEFAULT_OPS, normalize
from repositories import (
    attempted_today_ids,
    due_exercise_ids,
    fetch_exercises,
    user_cards,
)

SKILLS = ("conjugacion", "casos", "verbos", "vocabulario", "oraciones")
_OLD = datetime.min.replace(tzinfo=timezone.utc)


def _least_recent_first(
    exercises: list[dict[str, Any]], cards: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Ordena por última revisión ascendente (lo más olvidado primero)."""
    return sorted(
        exercises,
        key=lambda e: (cards.get(e["id"], {}).get("updated_at") or _OLD, e["id"]),
    )


def select_exercise(user_id: int, skill: str | None = None, lang: str = "ru") -> dict[str, Any] | None:
    """Elige el siguiente ejercicio con variedad y maestría (UC-002 BR-04/07/08).

    Prioridad:
      1. Tarjetas vencidas (incluye el repaso de mantenimiento de las dominadas).
      2. Ejercicios nunca vistos del nivel más bajo disponible.
      3. Ejercicios no dominados, empezando por el que hace más tiempo no se ve.
      4. Si todo está dominado o ya se respondió hoy, el más antiguo.
    """
    attempted = attempted_today_ids(user_id)
    cards = user_cards(user_id)

    # 1) Vencidas: se respeta el orden de repaso, con algo de azar entre las 10
    #    más atrasadas para que dos días seguidos no empiecen igual.
    due_ids = due_exercise_ids(user_id, en_practica=True)
    due_by_id = (
        {e["id"]: e for e in fetch_exercises(ids=due_ids, lang=lang)}
        if due_ids else {}
    )
    due = [
        due_by_id[ex_id]
        for ex_id in due_ids
        if ex_id in due_by_id
        and ex_id not in attempted
        and (skill is None or due_by_id[ex_id]["skill"] == skill)
    ]
    if due:
        return random.choice(due[:10])

    active = fetch_exercises(skill=skill, lang=lang)
    candidates = [e for e in active if e["id"] not in attempted]

    # 2) Nuevos: se introducen antes de reciclar lo ya visto.
    fresh = [e for e in candidates if e["id"] not in cards]
    if fresh:
        min_nivel = min(e["nivel"] for e in fresh)
        return random.choice([e for e in fresh if e["nivel"] == min_nivel])

    # 3) No dominados: el que hace más tiempo no se repasa (evita repetir a diario).
    weak = [e for e in candidates if cards[e["id"]].get("mastered_at") is None]
    if weak:
        return random.choice(_least_recent_first(weak, cards)[:5])

    # 4) Todo dominado o ya respondido hoy: repaso de mantenimiento del más antiguo.
    if candidates:
        return _least_recent_first(candidates, cards)[0]
    return None


def select_standalone_exercise(
    user_id: int, skills: list[str] | tuple[str, ...], lang: str = "ru",
) -> dict[str, Any] | None:
    """Ejercicios de comandos propios (género/plural, sufijos), fuera de /practicar.

    Aplica la misma prioridad que /practicar (vencidas → nuevas → no dominadas)
    pero acotado a las skills del comando y a los sets con `en_practica = false`.
    """
    attempted = attempted_today_ids(user_id)
    cards = user_cards(user_id)

    due_ids = due_exercise_ids(user_id, en_practica=False)
    due_by_id = (
        {e["id"]: e for e in fetch_exercises(ids=due_ids, lang=lang, en_practica=False)}
        if due_ids else {}
    )
    due = [
        due_by_id[ex_id]
        for ex_id in due_ids
        if ex_id in due_by_id
        and ex_id not in attempted
        and due_by_id[ex_id]["skill"] in skills
    ]
    if due:
        return random.choice(due[:10])

    active = fetch_exercises(skills=skills, lang=lang, en_practica=False)
    candidates = [e for e in active if e["id"] not in attempted]

    fresh = [e for e in candidates if e["id"] not in cards]
    if fresh:
        return random.choice(fresh)

    weak = [e for e in candidates if cards[e["id"]].get("mastered_at") is None]
    if weak:
        return random.choice(_least_recent_first(weak, cards)[:5])

    if candidates:
        return _least_recent_first(candidates, cards)[0]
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
    if card.get("mastered"):
        lines.append("🏆 Ejercicio dominado: vuelve sólo como repaso de mantenimiento.")
    lines.append(
        f"Tarjeta: {card['state']} · intervalo {card['interval_days']} d · "
        f"ease {card['ease_factor']}"
    )
    return "\n\n".join(lines)
