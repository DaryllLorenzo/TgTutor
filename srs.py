"""Reglas de maestría y repaso de mantenimiento (UC-002).

La repetición espaciada decide *cuándo* vuelve una tarjeta; la maestría decide
*cuándo dejar de mostrarla a diario*. Todo es configurable por entorno para no
tocar código: ver docs/specs/UC-002-repeticion-espaciada.md.

Resumen de la regla (por defecto):

    mastery_score = (intentos + aciertos) / 2
    dominado = mastery_score >= 4
              y aciertos >= 4
              y precision (aciertos / intentos) >= 0.85
              y intervalo >= 21 dias
              y ease_factor >= 2.5

Una tarjeta dominada se retira del pool diario y sólo vuelve como repaso de
mantenimiento cada MASTERY_INTERVAL_DAYS días (90 por defecto). Un fallo la
devuelve al pool normal (relearning).
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class MasteryRules:
    """Umbrales de maestría. Los defaults son la configuración recomendada."""

    min_score: float = 4.0
    min_correct: int = 4
    min_accuracy: float = 0.85
    min_interval_days: int = 21
    min_ease: float = 2.5
    maintenance_interval_days: int = 90
    max_interval_days: int = 365

    @classmethod
    def from_env(cls) -> "MasteryRules":
        return cls(
            min_score=float(os.environ.get("MASTERY_MIN_SCORE", "4")),
            min_correct=int(os.environ.get("MASTERY_MIN_CORRECT", "4")),
            min_accuracy=float(os.environ.get("MASTERY_MIN_ACCURACY", "0.85")),
            min_interval_days=int(os.environ.get("MASTERY_MIN_INTERVAL", "21")),
            min_ease=float(os.environ.get("MASTERY_MIN_EASE", "2.5")),
            maintenance_interval_days=int(os.environ.get("MASTERY_INTERVAL_DAYS", "90")),
            max_interval_days=int(os.environ.get("MASTERY_MAX_INTERVAL", "365")),
        )

    @staticmethod
    def accuracy(correct_count: int, seen_count: int) -> float:
        return correct_count / seen_count if seen_count else 0.0

    @staticmethod
    def mastery_score(correct_count: int, seen_count: int) -> float:
        """Indicador pedido: promedio simple de intentos y aciertos."""
        return (seen_count + correct_count) / 2

    def is_mastered(
        self,
        correct_count: int,
        seen_count: int,
        interval_days: int,
        ease_factor: float,
    ) -> bool:
        return (
            self.mastery_score(correct_count, seen_count) >= self.min_score
            and correct_count >= self.min_correct
            and self.accuracy(correct_count, seen_count) >= self.min_accuracy
            and interval_days >= self.min_interval_days
            and ease_factor >= self.min_ease
        )

    def maintenance_interval(self, current_interval: int) -> int:
        """Intervalo de una tarjeta dominada: largo, pero acotado."""
        return min(
            max(current_interval, self.maintenance_interval_days),
            self.max_interval_days,
        )


RULES = MasteryRules.from_env()
