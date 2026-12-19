"""Cliente de OpenRouter para la Fase 2 (IA).

La IA se usa SOLO para texto libre (no genera ejercicios del pool):
  1. Sugerir una tarea de escritura (tema + palabras obligatorias + mínimo).
  2. Corregir semánticamente lo que escribe el estudiante.

Modelo por defecto: `nvidia/nemotron-3.5-lightning:free` (free, con el razonamiento
desactivado en la petición para que no se gaste el presupuesto de tokens pensando).
Se puede cambiar con la variable de entorno `OPENROUTER_MODEL` sin tocar código.

Todo es tolerante a fallos: si la IA no responde, se devuelve None y el flujo
tradicional sigue funcionando.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "nvidia/nemotron-3.5-lightning:free"
# Si el modelo primario falla o está saturado (429), se prueban estos free.
# Los modelos actuales de OpenRouter razonan por defecto; el razonamiento se
# desactiva en la petición (ver chat) para que devuelvan contenido y no gasten
# todo el max_tokens pensando.
FALLBACK_MODELS = (
    "google/gemma-4-31b-it:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "openrouter/free",
)

SKILLS = ("conjugacion", "casos", "verbos", "vocabulario", "oraciones")

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def get_model() -> str:
    return os.environ.get("OPENROUTER_MODEL", DEFAULT_MODEL)


def _api_key() -> str | None:
    return os.environ.get("OPEN_ROUTER_API_KEY")


def chat(
    messages: list[dict[str, str]],
    max_tokens: int = 3000,
    temperature: float = 0.6,
    retries: int = 2,
    model: str | None = None,
) -> str | None:
    """Llama a OpenRouter y devuelve el contenido (str) o None si falla."""
    key = _api_key()
    if not key:
        logger.warning("OPEN_ROUTER_API_KEY no configurada")
        return None

    model_name = model or get_model()
    body: dict[str, Any] = {
        "model": model_name,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        # Muchos modelos free razonan por defecto y agotan max_tokens sin
        # devolver content; para estas tareas no hace falta razonamiento.
        "reasoning": {"enabled": False},
    }
    payload = json.dumps(body).encode()

    for attempt in range(retries):
        req = urllib.request.Request(
            API_URL,
            data=payload,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read())
            choices = data.get("choices") or []
            first = choices[0] if choices else None
            message = (first or {}).get("message") or {}
            content = message.get("content") or ""
            if content.strip():
                return content
            logger.warning(
                "OpenRouter %s sin contenido (finish_reason=%s)",
                model_name,
                (first or {}).get("finish_reason"),
            )
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            logger.warning("OpenRouter %s HTTP %s: %s", model_name, exc.code, detail)
            # 429/5xx son transitorios (pool compartido); el resto no reintenta.
            if exc.code not in (429, 500, 502, 503, 504):
                return None
        except Exception as exc:  # noqa: BLE001 - cualquier fallo de red: reintentar
            logger.warning("OpenRouter %s error de red: %r", model_name, exc)
        time.sleep(3 * (attempt + 1))
    return None


def _chat_any(messages: list[dict[str, str]], **kwargs: Any) -> str | None:
    """Prueba el modelo primario y, si falla, la cadena de fallback."""
    models = dict.fromkeys((get_model(), *FALLBACK_MODELS))
    for model in models:
        content = chat(messages, model=model, **kwargs)
        if content:
            return content
    return None


def extract_json(text: str) -> dict[str, Any] | None:
    """Saca el primer objeto JSON de una respuesta (ignora ```json fences)."""
    if not text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\n?", "", cleaned)
        cleaned = re.sub(r"\n?```$", "", cleaned).strip()
    match = _JSON_RE.search(cleaned)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def suggest_writing_task(lang: str = "ru", nivel: int = 1) -> dict[str, Any] | None:
    """Pide a la IA un tema de escritura con palabras obligatorias y un mínimo.

    Devuelve {tema, palabras, min, skill} o None.
    """
    system = (
        "Eres un tutor de ruso. Devuelves SOLO un JSON válido, sin markdown ni texto extra. "
        "El tema y la explicación van en español; las palabras obligatorias en ruso (minúsculas)."
    )
    user = (
        f"Propón UNA tarea de escritura en ruso nivel A{nivel}. "
        "Debe incluir: un tema concreto, 5 o 6 palabras obligatorias en ruso, "
        "y un mínimo de palabras entre 80 y 120. "
        'Devuelve exactamente: {"tema":"...","palabras":["...","...","...","...","..."],'
        '"min":100,"skill":"oraciones"}'
    )
    content = _chat_any(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        max_tokens=1500,
    )
    data = extract_json(content or "")
    if not data:
        return None
    tema = data.get("tema")
    palabras = data.get("palabras")
    try:
        min_words = int(data.get("min", 100))
    except (TypeError, ValueError):
        min_words = 100
    if not isinstance(tema, str) or not tema.strip():
        return None
    if not isinstance(palabras, list) or not all(isinstance(p, str) for p in palabras):
        return None
    skill = data.get("skill") if data.get("skill") in SKILLS else "oraciones"
    return {
        "tema": tema.strip(),
        "palabras": palabras[:6],
        "min": max(40, min(min_words, 200)),
        "skill": skill,
    }


def grade_free_text(prompt: str, answer: str, lang: str = "ru") -> dict[str, Any] | None:
    """Corrige semánticamente una respuesta abierta. Devuelve dict o None."""
    system = (
        "Eres un tutor de ruso. Evalúas la respuesta de un estudiante. "
        "Devuelves SOLO JSON válido: "
        '{"correct":true,"score":90,"feedback":"explicación breve en español",'
        '"corrected":"versión corregida en ruso"}. '
        "correct es true si la respuesta cumple la tarea y no tiene errores graves."
    )
    user = f"Consigna: {prompt}\nRespuesta del estudiante: {answer}"
    content = _chat_any(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        max_tokens=1500,
    )
    data = extract_json(content or "")
    if not data or "correct" not in data:
        return None
    return {
        "correct": bool(data.get("correct")),
        "score": data.get("score"),
        "feedback": str(data.get("feedback") or ""),
        "corrected": str(data.get("corrected") or ""),
    }


def suggest_sentence_task(lang: str = "ru", nivel: int = 1) -> dict[str, Any] | None:
    """Pide a la IA palabras para que el estudiante componga una oración.

    Devuelve {palabras, significados, consigna, pista} o None.
    """
    system = (
        "Eres un tutor de ruso. Devuelves SOLO un JSON válido, sin markdown ni texto extra. "
        "Las palabras obligatorias y la consigna van en ruso; las traducciones y la pista, en español."
    )
    user = (
        f"Propón UN ejercicio de construcción de oraciones en ruso nivel A{nivel}. "
        "Elige EXACTAMENTE 4 palabras frecuentes (sustantivos, verbos y adjetivos) que se puedan "
        "combinar en una sola oración natural. Incluye la traducción al español de cada palabra "
        "(solo la traducción, sin repetir la palabra rusa). "
        'Devuelve exactamente: {"palabras":["...","...","...","..."],'
        '"significados":["...","...","...","..."],'
        '"consigna":"...","pista":"..."}'
    )
    content = _chat_any(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        max_tokens=1200,
    )
    data = extract_json(content or "")
    if not data:
        return None
    palabras = data.get("palabras")
    significados = data.get("significados")
    if not isinstance(palabras, list) or not palabras:
        return None
    palabras = [str(p).strip() for p in palabras if str(p).strip()][:5]
    if not palabras:
        return None
    if not isinstance(significados, list):
        significados = []
    significados = [str(s).strip() for s in significados][:len(palabras)]
    significados += [""] * (len(palabras) - len(significados))
    consigna = data.get("consigna")
    if not isinstance(consigna, str) or not consigna.strip():
        consigna = "Formá una oración en ruso que use todas las palabras."
    return {
        "palabras": palabras,
        "significados": significados,
        "consigna": consigna.strip(),
        "pista": str(data.get("pista") or "").strip(),
    }


def grade_sentence(words: list[str], answer: str, lang: str = "ru") -> dict[str, Any] | None:
    """Corrige una oración compuesta y propone mejoras. Devuelve dict o None."""
    system = (
        "Eres un tutor de ruso. Corriges una oración escrita por un estudiante. "
        "Devuelves SOLO JSON válido: "
        '{"correct":true,"score":90,"usa_todas":true,'
        '"feedback":"explicación breve en español",'
        '"corrected":"oración corregida en ruso",'
        '"sugerencias":["mejora 1 en ruso con su explicación","mejora 2"]}. '
        "correct es true sólo si la oración es gramatical, tiene sentido y usa todas "
        "las palabras obligatorias. feedback y las explicaciones van en español."
    )
    user = (
        f"Palabras obligatorias: {', '.join(words)}\n"
        f"Oración del estudiante: {answer}"
    )
    content = _chat_any(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        max_tokens=1500,
    )
    data = extract_json(content or "")
    if not data or "correct" not in data:
        return None
    sugerencias = data.get("sugerencias")
    if not isinstance(sugerencias, list):
        sugerencias = []
    sugerencias = [str(s).strip() for s in sugerencias if str(s).strip()][:4]
    return {
        "correct": bool(data.get("correct")),
        "score": data.get("score"),
        "usa_todas": bool(data.get("usa_todas", True)),
        "feedback": str(data.get("feedback") or ""),
        "corrected": str(data.get("corrected") or ""),
        "sugerencias": sugerencias,
    }