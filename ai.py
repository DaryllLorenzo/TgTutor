"""Cliente de OpenRouter para la Fase 2 (IA).

Se usa para dos cosas que la Fase 1 no cubría:
  1. Generar ejercicios nuevos (batch diario) en el pool de práctica.
  2. Corregir respuestas de texto libre (`ai_free_text`) de forma semántica.

Modelo por defecto: `baidu/ernie-5.5-flash-preview:free` (free, poco congestionado
comparado con los pools saturados de Gemma/DeepSeek). Se puede cambiar con la
variable de entorno `OPENROUTER_MODEL` sin tocar código.

Todo es tolerante a fallos: si la IA no responde, se devuelve None/[] y la
práctica tradicional sigue funcionando.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any

from dotenv import load_dotenv

load_dotenv()

API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "baidu/ernie-5.5-flash-preview:free"
# Si el modelo primario está saturado (429), se prueban estos (free, poco cargados).
FALLBACK_MODELS = ("particle-ai/particle-1:free", "liquid/lfm-3-1.7b:free")

SKILLS = ("conjugacion", "casos", "verbos", "vocabulario", "oraciones")
TIPOS = ("fill_blank", "multiple_choice", "multiple_select", "ai_free_text")

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def get_model() -> str:
    return os.environ.get("OPENROUTER_MODEL", DEFAULT_MODEL)


def _api_key() -> str | None:
    return os.environ.get("OPEN_ROUTER_API_KEY")


def chat(
    messages: list[dict[str, str]],
    max_tokens: int = 3000,
    temperature: float = 0.6,
    retries: int = 3,
    model: str | None = None,
) -> str | None:
    """Llama a OpenRouter y devuelve el contenido (str) o None si falla."""
    key = _api_key()
    if not key:
        return None

    payload = json.dumps({
        "model": model or get_model(),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }).encode()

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
            if choices:
                content = (choices[0].get("message") or {}).get("content") or ""
                if content.strip():
                    return content
        except urllib.error.HTTPError as exc:
            # 429/5xx son transitorios (pool compartido); el resto no reintenta.
            if exc.code not in (429, 500, 502, 503, 504):
                return None
        except Exception:  # noqa: BLE001 - cualquier fallo de red: reintentar
            pass
        time.sleep(4 * (attempt + 1))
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


def _valid_exercise(ex: dict[str, Any]) -> bool:
    tipo = ex.get("tipo")
    if tipo not in TIPOS or ex.get("skill") not in SKILLS:
        return False
    if not isinstance(ex.get("prompt"), str) or not ex["prompt"].strip():
        return False
    if tipo in ("multiple_choice", "multiple_select"):
        ops = ex.get("opciones")
        corr = ex.get("correctas")
        if not isinstance(ops, list) or not isinstance(corr, list) or not corr:
            return False
        if not set(corr).issubset(set(ops)):
            return False
        if tipo == "multiple_choice" and len(corr) != 1:
            return False
    elif tipo == "fill_blank":
        if not isinstance(ex.get("respuestas"), list) or not ex["respuestas"]:
            return False
    return True


def _chat_any(messages: list[dict[str, str]], **kwargs: Any) -> str | None:
    """Prueba el modelo primario y, si falla, la cadena de fallback."""
    for model in (get_model(), *FALLBACK_MODELS):
        content = chat(messages, model=model, **kwargs)
        if content:
            return content
    return None


def _normalize_correctas(ex: dict[str, Any]) -> None:
    """El modelo suele devolver 'a'/'b' o índices; los mapea al texto de la opción."""
    ops = ex.get("opciones")
    corr = ex.get("correctas")
    if not isinstance(ops, list) or not isinstance(corr, list):
        return
    mapped: list[str] = []
    for c in corr:
        if isinstance(c, str) and c in ops:
            mapped.append(c)
            continue
        idx: int | None = None
        if isinstance(c, str) and len(c) == 1 and c.isalpha():
            idx = ord(c.lower()) - ord("a")
        elif isinstance(c, str) and c.isdigit():
            idx = int(c)
        elif isinstance(c, int):
            idx = c
        if idx is not None and 0 <= idx < len(ops):
            mapped.append(ops[idx])
    ex["correctas"] = mapped


def generate_exercises(lang: str = "ru", n: int = 8, nivel: int = 1) -> list[dict[str, Any]]:
    """Pide a la IA un batch de ejercicios y los devuelve validados."""
    n = max(1, min(n, 10))
    system = (
        "Eres un tutor de ruso. Devuelves SOLO un JSON válido, sin markdown ni texto extra. "
        "Los prompts y explicaciones van en español; el contenido ruso en cirílico."
    )
    user = (
        f"Genera {n} ejercicios de ruso nivel A{nivel} variados y SIN repetir contenido. "
        "Reparte entre estos tipos: multiple_choice, multiple_select, fill_blank y ai_free_text "
        "(al menos 1 ai_free_text: una tarea abierta de escritura de 2-3 frases). "
        "Reparte entre las skills: conjugacion, casos, verbos, vocabulario, oraciones. "
        "Devuelve exactamente este esquema: "
        '{"exercises":[{"tipo":"multiple_choice","skill":"casos","nivel":1,'
        '"prompt":"...","opciones":["a","b","c","d"],"correctas":["b"],"explicacion":"..."},'
        '{"tipo":"ai_free_text","skill":"oraciones","nivel":1,"prompt":"...","explicacion":"..."}]}'
    )
    content = _chat_any(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        max_tokens=6000,
    )
    data = extract_json(content or "")
    if not data or not isinstance(data.get("exercises"), list):
        return []
    out: list[dict[str, Any]] = []
    for ex in data["exercises"]:
        if not isinstance(ex, dict):
            continue
        if ex.get("tipo") in ("multiple_choice", "multiple_select"):
            _normalize_correctas(ex)
        if _valid_exercise(ex):
            out.append(ex)
    return out[:n]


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