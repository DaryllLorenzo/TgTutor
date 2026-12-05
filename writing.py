"""Tareas de escritura larga (fin de semana)."""

from __future__ import annotations

import random
from typing import Any

TASKS: list[dict[str, Any]] = [
    {
        "id": "rutina-001",
        "tema": "Mi rutina de estudio de ruso",
        "palabras": ["каждый день", "учить", "русский язык", "упражнение", "словарь", "писать"],
        "min": 60,
        "skill": "oraciones",
    },
    {
        "id": "ciudad-001",
        "tema": "Un fin de semana en la ciudad",
        "palabras": ["магазин", "купить", "кофе", "друг", "гулять", "вечер"],
        "min": 80,
        "skill": "vocabulario",
    },
    {
        "id": "familia-001",
        "tema": "Mi familia",
        "palabras": ["семья", "мать", "отец", "сестра", "работать", "любить"],
        "min": 60,
        "skill": "oraciones",
    },
]


def pick_task() -> dict[str, Any]:
    return random.choice(TASKS)


def format_task(task: dict[str, Any]) -> str:
    palabras = ", ".join(task["palabras"])
    return (
        "✍️ Escritura libre\n\n"
        f"Tema: {task['tema']}\n"
        f"Usa estas palabras: {palabras}\n"
        f"Mínimo: {task['min']} palabras\n\n"
        "Escribí un párrafo y mandalo como mensaje. Se guarda en tu BD para revisar tu progreso."
    )
