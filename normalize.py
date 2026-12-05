"""Normalización de respuestas para free_text / fill_blank (UC-005 BR-04)."""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable

DEFAULT_OPS: tuple[str, ...] = ("lower", "trim", "collapse_spaces", "strip_punct")
ALLOWED_OPS = {
    "lower", "trim", "collapse_spaces", "strip_punct", "strip_accents", "yo_to_e",
}


def normalize(text: str, ops: Iterable[str] | None = None) -> str:
    """Aplica los normalizadores en el orden dado (default: DEFAULT_OPS)."""
    result = text
    for op in list(ops) if ops is not None else list(DEFAULT_OPS):
        if op == "lower":
            result = result.lower()
        elif op == "trim":
            result = result.strip()
        elif op == "collapse_spaces":
            result = re.sub(r"\s+", " ", result).strip()
        elif op == "strip_punct":
            result = re.sub(r"[^\w\s]", "", result, flags=re.UNICODE)
        elif op == "strip_accents":
            result = "".join(
                c for c in unicodedata.normalize("NFD", result)
                if unicodedata.category(c) != "Mn"
            )
        elif op == "yo_to_e":
            result = result.replace("ё", "е")
        else:
            raise ValueError(f"Normalizador desconocido: {op}")
    return result
