#!/usr/bin/env python3
"""Convierte docs/ejercicios/**/*.md en SQL idempotente para Neon.

Uso:
    uv run python scripts/build_exercises.py            # escribe build/exercises.sql
    uv run python scripts/build_exercises.py --check    # solo valida
    uv run python scripts/build_exercises.py --stdout   # imprime el SQL

El SQL es seguro de ejecutar varias veces: usa ON CONFLICT (id) y, para los
ejercicios que desaparecieron del .md, activo = false (nunca DELETE).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = REPO_ROOT / "docs" / "ejercicios"
DEFAULT_OUT = REPO_ROOT / "build" / "exercises.sql"

SKILLS = {
    "conjugacion", "casos", "verbos", "vocabulario", "oraciones", "genero", "plural",
    "prefijos", "sufijos",
}
TIPOS = {"fill_blank", "multiple_choice", "multiple_select", "free_text"}
NORMALIZERS = {
    "lower", "trim", "collapse_spaces", "strip_punct", "strip_accents", "yo_to_e",
}
DEFAULT_NORMALIZERS = ["lower", "trim", "collapse_spaces", "strip_punct"]
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HEADING_RE = re.compile(r"^##\s+(\S+)\s*$")
FIELD_RE = re.compile(r"^-\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.*)$")


class Raw:
    """SQL literal sin comillas (now())."""

    def __init__(self, sql: str) -> None:
        self.sql = sql


@dataclass
class Exercise:
    id: str
    line: int
    fields: dict[str, tuple[Any, int]] = field(default_factory=dict)


@dataclass
class ExerciseSet:
    path: Path
    set_id: str
    titulo: str
    skill: str
    lang: str
    nivel: int
    tags: list[str]
    material: str | None
    version: int
    activo: bool
    en_practica: bool
    exercises: list[dict[str, Any]] = field(default_factory=list)


def relpath(path: Path) -> Path:
    try:
        return path.relative_to(REPO_ROOT)
    except ValueError:
        return path


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, path: Path, line: int, message: str) -> None:
        self.errors.append(f"{relpath(path)}:{max(line, 1)}: {message}")

    def warn(self, path: Path, line: int, message: str) -> None:
        self.warnings.append(f"{relpath(path)}:{max(line, 1)}: {message}")


def sql_lit(value: Any) -> str:
    if isinstance(value, Raw):
        return value.sql
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    raise TypeError(f"No se puede serializar a SQL: {type(value).__name__}")


def sql_array(items: list[str]) -> Raw:
    return Raw("ARRAY[" + ", ".join(sql_lit(i) for i in items) + "]::text[]")


def sql_json(obj: dict[str, Any]) -> Raw:
    return Raw(sql_lit(json.dumps(obj, ensure_ascii=False, sort_keys=True)) + "::jsonb")


def upsert(table: str, conflict: str, values: dict[str, Any], updates: list[str]) -> str:
    cols = ", ".join(values)
    vals = ", ".join(sql_lit(v) for v in values.values())
    set_clause = ",\n  ".join(f"{col} = EXCLUDED.{col}" for col in updates)
    return (
        f"INSERT INTO {table} ({cols})\n"
        f"VALUES ({vals})\n"
        f"ON CONFLICT ({conflict}) DO UPDATE SET\n  {set_clause};"
    )


def parse_yaml_value(raw: str, path: Path, line: int, report: Report) -> Any:
    if not raw.strip():
        return None
    try:
        return yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        report.error(path, line, f"YAML inválido: {exc}")
        return None


def read_file(path: Path, report: Report) -> tuple[dict[str, Any] | None, list[Exercise]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        report.error(path, 1, "falta el frontmatter (la primera línea debe ser '---')")
        return None, []

    closing = next(
        (i for i, line in enumerate(lines[1:], start=1) if line.strip() == "---"),
        None,
    )
    if closing is None:
        report.error(path, 1, "frontmatter sin cierre '---'")
        return None, []

    try:
        front = yaml.safe_load("\n".join(lines[1:closing]))
    except yaml.YAMLError as exc:
        report.error(path, 2, f"frontmatter YAML inválido: {exc}")
        return None, []
    if not isinstance(front, dict):
        report.error(path, 2, "el frontmatter debe ser un objeto YAML")
        return None, []

    exercises: list[Exercise] = []
    current: Exercise | None = None
    for lineno, line in enumerate(lines[closing + 1:], start=closing + 2):
        heading = HEADING_RE.match(line)
        if heading:
            current = Exercise(heading.group(1), lineno)
            exercises.append(current)
            continue
        match = FIELD_RE.match(line)
        if match and current is not None:
            key, raw = match.groups()
            if key in current.fields:
                report.error(path, lineno, f"campo duplicado '{key}' en {current.id}")
            current.fields[key] = (parse_yaml_value(raw, path, lineno, report), lineno)
    return front, exercises


def require_str(
    fields: dict[str, tuple[Any, int]], key: str, path: Path, report: Report,
    default: str | None = None, required: bool = True,
) -> str | None:
    if key not in fields:
        if required:
            report.error(path, 0, f"falta campo obligatorio '{key}'")
        return default
    value, line = fields[key]
    if not isinstance(value, str) or not value.strip():
        report.error(path, line, f"'{key}' debe ser un texto no vacío")
        return default
    return value


def optional_str(
    fields: dict[str, tuple[Any, int]], key: str, path: Path, report: Report,
) -> str | None:
    if key not in fields:
        return None
    value, line = fields[key]
    if value is None:
        return None
    if not isinstance(value, str):
        report.error(path, line, f"'{key}' debe ser texto")
        return None
    return value


def optional_int(
    fields: dict[str, tuple[Any, int]], key: str, path: Path, report: Report,
    default: int | None = None, lo: int | None = None, hi: int | None = None,
) -> int | None:
    if key not in fields:
        return default
    value, line = fields[key]
    if isinstance(value, bool) or not isinstance(value, int):
        report.error(path, line, f"'{key}' debe ser un entero")
        return default
    if lo is not None and value < lo or hi is not None and value > hi:
        report.error(path, line, f"'{key}' fuera de rango ({lo}..{hi})")
    return value


def optional_bool(
    fields: dict[str, tuple[Any, int]], key: str, path: Path, report: Report,
    default: bool = True,
) -> bool:
    if key not in fields:
        return default
    value, line = fields[key]
    if not isinstance(value, bool):
        report.error(path, line, f"'{key}' debe ser true o false")
        return default
    return value


def optional_list(
    fields: dict[str, tuple[Any, int]], key: str, path: Path, report: Report,
) -> list[str] | None:
    if key not in fields:
        return None
    value, line = fields[key]
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(i, str) for i in value):
        report.error(path, line, f"'{key}' debe ser una lista de textos")
        return []
    return value


def build_set(front: dict[str, Any], path: Path, report: Report) -> dict[str, Any] | None:
    def fget(key: str) -> tuple[Any, int]:
        value = front.get(key)
        return value, 1

    fields = {key: fget(key) for key in front}
    set_id = require_str(fields, "set_id", path, report)
    titulo = require_str(fields, "titulo", path, report)
    skill = require_str(fields, "skill", path, report)
    lang = require_str(fields, "lang", path, report)
    nivel = optional_int(fields, "nivel", path, report, lo=1, hi=5)
    tags = optional_list(fields, "tags", path, report) or []
    material = optional_str(fields, "material", path, report)
    version = optional_int(fields, "version", path, report, default=1, lo=1)
    activo = optional_bool(fields, "activo", path, report)
    en_practica = optional_bool(fields, "en_practica", path, report)

    if set_id and not SLUG_RE.match(set_id):
        report.error(path, 1, f"set_id '{set_id}' no es un slug válido")
    if skill and skill not in SKILLS:
        report.error(path, 1, f"skill '{skill}' no permitido")
    if nivel is None:
        report.error(path, 1, "falta 'nivel' (1..5)")
    if set_id and not set_id.endswith(path.stem):
        report.error(
            path, 1,
            f"set_id '{set_id}' no termina con el nombre de archivo '{path.stem}'",
        )
    if material and not (REPO_ROOT / material).exists():
        report.warn(path, 1, f"material no encontrado: {material}")

    return {
        "set_id": set_id, "titulo": titulo, "skill": skill, "lang": lang,
        "nivel": nivel, "tags": tags, "material": material,
        "version": version, "activo": activo, "en_practica": en_practica,
    }


def build_exercise(
    ex: Exercise, set_info: dict[str, Any], path: Path, report: Report,
) -> dict[str, Any]:
    fields = ex.fields
    base_line = ex.line
    if not SLUG_RE.match(ex.id):
        report.error(path, base_line, f"id '{ex.id}' no es un slug válido")

    tipo = require_str(fields, "tipo", path, report)
    if tipo and tipo not in TIPOS:
        report.error(path, fields["tipo"][1], f"tipo '{tipo}' no permitido")
    orden = optional_int(fields, "orden", path, report)
    if orden is None:
        report.error(path, base_line, "falta campo obligatorio 'orden'")
    prompt = require_str(fields, "prompt", path, report)
    pista = optional_str(fields, "pista", path, report)
    explicacion = optional_str(fields, "explicacion", path, report)
    tags = optional_list(fields, "tags", path, report) or []
    nivel = optional_int(fields, "nivel", path, report, default=set_info["nivel"], lo=1, hi=5)
    activo = optional_bool(fields, "activo", path, report)
    en_practica = optional_bool(fields, "en_practica", path, report, default=set_info["en_practica"])
    normalizar = optional_list(fields, "normalizar", path, report)
    if normalizar is not None:
        bad = [n for n in normalizar if n not in NORMALIZERS]
        if bad:
            report.error(path, fields["normalizar"][1], f"normalizadores no permitidos: {bad}")

    respuestas = optional_list(fields, "respuestas", path, report)
    opciones = optional_list(fields, "opciones", path, report)
    correctas = optional_list(fields, "correctas", path, report)

    payload: dict[str, Any] = {}
    if tipo == "fill_blank":
        if not respuestas:
            report.error(path, base_line, "fill_blank requiere 'respuestas' no vacías")
        if prompt and "___" not in prompt:
            report.error(path, fields["prompt"][1], "fill_blank: 'prompt' debe contener ___")
        if respuestas:
            payload["respuestas"] = respuestas
        if normalizar is not None:
            payload["normalizar"] = normalizar
    elif tipo == "multiple_choice":
        if not opciones:
            report.error(path, base_line, "multiple_choice requiere 'opciones'")
        if len(set(opciones)) != len(opciones):
            report.error(path, base_line, "opciones duplicadas")
        if not correctas or len(correctas) != 1:
            report.error(path, base_line, "multiple_choice requiere exactamente 1 'correctas'")
        elif correctas[0] not in opciones:
            report.error(path, base_line, f"correcta '{correctas[0]}' no está en opciones")
        if opciones:
            payload["opciones"] = opciones
        if correctas:
            payload["correctas"] = correctas
    elif tipo == "multiple_select":
        if not opciones:
            report.error(path, base_line, "multiple_select requiere 'opciones'")
        if len(set(opciones)) != len(opciones):
            report.error(path, base_line, "opciones duplicadas")
        if not correctas:
            report.error(path, base_line, "multiple_select requiere al menos 1 'correctas'")
        else:
            if len(set(correctas)) != len(correctas):
                report.error(path, base_line, "correctas duplicadas")
            for c in correctas:
                if c not in (opciones or []):
                    report.error(path, base_line, f"correcta '{c}' no está en opciones")
        if opciones:
            payload["opciones"] = opciones
        if correctas:
            payload["correctas"] = correctas
    elif tipo == "free_text":
        if not respuestas:
            report.error(path, base_line, "free_text requiere 'respuestas' no vacías")
        if respuestas:
            payload["respuestas"] = respuestas
        payload["normalizar"] = normalizar if normalizar is not None else DEFAULT_NORMALIZERS
    if pista:
        payload["pista"] = pista
    if explicacion:
        payload["explicacion"] = explicacion

    return {
        "id": ex.id,
        "set_id": set_info["set_id"],
        "tipo": tipo,
        "skill": set_info["skill"],
        "lang": set_info["lang"],
        "nivel": nivel,
        "orden": orden,
        "prompt": prompt,
        "payload": payload,
        "tags": tags,
        "activo": bool(set_info["activo"]) and activo,
        "en_practica": bool(set_info["en_practica"]) and en_practica,
        "version": set_info["version"],
    }


def collect(root: Path, report: Report) -> list[ExerciseSet]:
    if not root.exists():
        report.errors.append(f"no existe el directorio {root}")
        return []

    files = sorted(p for p in root.rglob("*.md") if not p.name.startswith("_"))
    if not files:
        report.errors.append(f"no hay archivos .md en {root}")
        return []

    seen_sets: dict[str, Path] = {}
    seen_ids: dict[str, Path] = {}
    sets: list[ExerciseSet] = []

    for path in files:
        front, raw_exercises = read_file(path, report)
        if front is None:
            continue
        set_info = build_set(front, path, report)
        set_id = set_info["set_id"]
        if set_id:
            if set_id in seen_sets:
                report.error(path, 1, f"set_id duplicado '{set_id}' (ya en {seen_sets[set_id].name})")
            else:
                seen_sets[set_id] = path
        if set_info["skill"] and set_info["set_id"] and set_info["skill"] not in set_info["set_id"]:
            report.warn(path, 1, "el prefijo del set_id no coincide con skill (convención)")

        result = ExerciseSet(path=path, set_id=set_id, titulo=set_info["titulo"],
                             skill=set_info["skill"], lang=set_info["lang"],
                             nivel=set_info["nivel"], tags=set_info["tags"],
                             material=set_info["material"], version=set_info["version"],
                             activo=set_info["activo"], en_practica=set_info["en_practica"])
        seen_orden: dict[int, str] = {}
        for raw in raw_exercises:
            if raw.id in seen_ids:
                report.error(path, raw.line, f"id duplicado '{raw.id}' (ya en {seen_ids[raw.id].name})")
            else:
                seen_ids[raw.id] = path
            ex = build_exercise(raw, set_info, path, report)
            if ex["orden"] is not None:
                if ex["orden"] in seen_orden:
                    report.error(path, raw.line, f"orden {ex['orden']} duplicado en el set")
                else:
                    seen_orden[ex["orden"]] = raw.id
            result.exercises.append(ex)
        sets.append(result)

    return sets


def generate_sql(sets: list[ExerciseSet], root: Path) -> str:
    total = sum(len(s.exercises) for s in sets)
    out = [
        "-- Generado por scripts/build_exercises.py — NO EDITAR A MANO",
        f"-- Fuente: {root.relative_to(REPO_ROOT) if root.is_relative_to(REPO_ROOT) else root}",
        f"-- Sets: {len(sets)} | Ejercicios: {total}",
        "-- Idempotente: ON CONFLICT + reconciliación con activo = false (nunca DELETE).",
        "",
        "BEGIN;",
        "",
    ]
    for s in sorted(sets, key=lambda x: x.set_id or ""):
        out.append(f"-- === Set {s.set_id} ({s.titulo}) ===")
        values = {
            "set_id": s.set_id, "titulo": s.titulo, "skill": s.skill, "lang": s.lang,
            "nivel": s.nivel, "tags": sql_array(s.tags), "material": s.material,
            "version": s.version, "activo": s.activo, "en_practica": s.en_practica,
            "updated_at": Raw("now()"),
        }
        out.append(upsert("exercise_sets", "set_id", values, [
            "titulo", "skill", "lang", "nivel", "tags", "material", "version", "activo",
            "en_practica", "updated_at",
        ]))
        out.append("")

        for ex in sorted(s.exercises, key=lambda e: (e["orden"] is None, e["orden"] or 0, e["id"])):
            values = {
                "id": ex["id"], "set_id": ex["set_id"], "tipo": ex["tipo"],
                "skill": ex["skill"], "lang": ex["lang"], "nivel": ex["nivel"],
                "orden": ex["orden"], "prompt": ex["prompt"], "payload": sql_json(ex["payload"]),
                "tags": sql_array(ex["tags"]), "activo": ex["activo"],
                "en_practica": ex["en_practica"],
                "version": ex["version"], "updated_at": Raw("now()"),
            }
            out.append(f"-- Ejercicio {ex['id']} (orden {ex['orden']}, {ex['tipo']})")
            out.append(upsert("exercises", "id", values, [
                "set_id", "tipo", "skill", "lang", "nivel", "orden", "prompt",
                "payload", "tags", "activo", "en_practica", "version", "updated_at",
            ]))
            out.append("")

        ids = [ex["id"] for ex in s.exercises]
        if ids:
            out.append("-- Reconciliación: lo que ya no está en el .md se desactiva")
            out.append(
                "UPDATE exercises SET activo = FALSE, updated_at = now()\n"
                f"WHERE set_id = {sql_lit(s.set_id)} AND id NOT IN ("
                + ", ".join(sql_lit(i) for i in ids)
                + ") AND activo = TRUE;"
            )
            out.append("")

    out.append("COMMIT;")
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="directorio con los .md")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="archivo SQL de salida")
    parser.add_argument("--stdout", action="store_true", help="imprimir SQL en vez de escribirlo")
    parser.add_argument("--check", action="store_true", help="solo validar, no generar SQL")
    args = parser.parse_args()

    report = Report()
    sets = collect(args.root, report)

    for warning in report.warnings:
        print(f"AVISO: {warning}", file=sys.stderr)

    if report.errors:
        print(f"ERROR: {len(report.errors)} problema(s):", file=sys.stderr)
        for error in report.errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    if args.check:
        total = sum(len(s.exercises) for s in sets)
        print(f"OK: {len(sets)} sets, {total} ejercicios, sin errores.")
        return 0

    sql = generate_sql(sets, args.root)
    if args.stdout:
        sys.stdout.write(sql)
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(sql, encoding="utf-8")
        print(f"OK: {args.out} escrito ({len(sql)} bytes).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
