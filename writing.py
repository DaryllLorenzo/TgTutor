"""Tareas de escritura larga (fin de semana / práctica libre).

Cada tarea propone un tema y un conjunto de palabras obligatorias. El mínimo de
palabras es alto a propósito (~100): el objetivo es practicar la redacción, no
rellenar huecos. Los textos se guardan siempre en `writing_submissions`.
"""

from __future__ import annotations

import random
from typing import Any

# `min` es el piso de palabras. Escalable: subilo/bajalo según la dificultad.
TASKS: list[dict[str, Any]] = [
    {
        "id": "rutina-001",
        "tema": "Mi rutina de estudio de ruso",
        "palabras": ["каждый день", "учить", "русский язык", "упражнение", "словарь", "писать"],
        "min": 100,
        "skill": "oraciones",
    },
    {
        "id": "ciudad-001",
        "tema": "Un fin de semana en la ciudad",
        "palabras": ["магазин", "купить", "кофе", "друг", "гулять", "вечер"],
        "min": 100,
        "skill": "vocabulario",
    },
    {
        "id": "familia-001",
        "tema": "Mi familia",
        "palabras": ["семья", "мать", "отец", "сестра", "работать", "любить"],
        "min": 100,
        "skill": "oraciones",
    },
    {
        "id": "trabajo-001",
        "tema": "Mi trabajo ideal",
        "palabras": ["работа", "начальник", "зарплата", "интересный", "команда", "проект"],
        "min": 100,
        "skill": "vocabulario",
    },
    {
        "id": "viaje-001",
        "tema": "Un viaje que recuerdo",
        "palabras": ["поезд", "билет", "гостиница", "море", "фотография", "впечатление"],
        "min": 110,
        "skill": "oraciones",
    },
    {
        "id": "comida-001",
        "tema": "La comida que me gusta cocinar",
        "palabras": ["готовить", "рецепт", "овощи", "вкус", "соль", "перец"],
        "min": 100,
        "skill": "vocabulario",
    },
    {
        "id": "planes-001",
        "tema": "Mis planes para el próximo mes",
        "palabras": ["месяц", "план", "встреча", "купить", "учить", "успеть"],
        "min": 100,
        "skill": "verbos",
    },
    {
        "id": "clima-001",
        "tema": "El clima y mi estado de ánimo",
        "palabras": ["погода", "дождь", "солнце", "холодно", "жарко", "настроение"],
        "min": 100,
        "skill": "vocabulario",
    },
]


def pick_task(exclude: set[str] | None = None) -> dict[str, Any]:
    """Elige una tarea al azar evitando repetir las últimas (si se pasan)."""
    exclude = exclude or set()
    pool = [t for t in TASKS if t["id"] not in exclude] or TASKS
    return random.choice(pool)


def format_task(task: dict[str, Any], source: str = "free") -> str:
    palabras = ", ".join(task["palabras"])
    etiqueta = {
        "weekly": "✍️ Escritura de fin de semana",
        "ai": "🤖 Escritura con IA",
    }.get(source, "✍️ Escritura libre")
    return (
        f"{etiqueta}\n\n"
        f"Tema: {task['tema']}\n"
        f"Usa estas palabras: {palabras}\n"
        f"Mínimo: {task['min']} palabras\n\n"
        "Escribí un párrafo y mandalo como mensaje. Se guarda en tu BD para revisar tu "
        "progreso y compartirlo con amigos."
    )