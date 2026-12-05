#!/usr/bin/env python3
"""Convierte voices/**/*.md en SQL idempotente para Neon.

Uso:
    uv run python scripts/build_voices.py --check
    uv run python scripts/build_voices.py            # → build/voices.sql
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = REPO_ROOT / "voices"
DEFAULT_OUT = REPO_ROOT / "build" / "voices.sql"

CATEGORIAS = {"excellent", "encouragement", "welcome_back", "normal", "progress"}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HEADING_RE = re.compile(r"^##\s+(\S+)(?:\s.*)?$")
FIELD_RE = re.compile(r"^-\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.*)$")


def relpath(path: Path) -> Path:
    try:
        return path.relative_to(REPO_ROOT)
    except ValueError:
        return path


def sql_lit(value: Any) -> str:
    if isinstance(value, _Raw):
        return value.sql
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    raise TypeError(type(value).__name__)


def parse(path: Path, errors: list[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        errors.append(f"{relpath(path)}:1: falta frontmatter")
        return {}, []
    closing = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"), None)
    if closing is None:
        errors.append(f"{relpath(path)}:1: frontmatter sin cierre")
        return {}, []
    try:
        front = yaml.safe_load("\n".join(lines[1:closing])) or {}
    except yaml.YAMLError as exc:
        errors.append(f"{relpath(path)}:2: YAML inválido: {exc}")
        return {}, []
    if not isinstance(front, dict):
        errors.append(f"{relpath(path)}:2: el frontmatter debe ser un objeto")
        return {}, []

    for key in ("voice_id", "nombre"):
        if not front.get(key):
            errors.append(f"{relpath(path)}:1: falta '{key}' en el frontmatter")
    chance = front.get("base_chance", 0.03)
    if not isinstance(chance, (int, float)) or not 0 <= float(chance) <= 1:
        errors.append(f"{relpath(path)}:1: base_chance debe estar entre 0 y 1")
    cooldown = front.get("cooldown_days", 7)
    if isinstance(cooldown, bool) or not isinstance(cooldown, int) or cooldown < 1:
        errors.append(f"{relpath(path)}:1: cooldown_days debe ser un entero >= 1")

    voices: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for lineno, line in enumerate(lines[closing + 1:], start=closing + 2):
        heading = HEADING_RE.match(line)
        if heading:
            number = heading.group(1)
            if number.isdigit():
                voice_id = f"{front.get('voice_id', 'voice')}-{number}"
                current = {"id": voice_id, "line": lineno, "fields": {}}
                voices.append(current)
            else:
                current = None  # sección explicativa, no una voz
            continue
        match = FIELD_RE.match(line)
        if match and current is not None:
            key, raw = match.groups()
            try:
                value = yaml.safe_load(raw) if raw.strip() else None
            except yaml.YAMLError as exc:
                errors.append(f"{relpath(path)}:{lineno}: YAML inválido: {exc}")
                value = None
            current["fields"][key] = value

    seen: set[str] = set()
    for item in voices:
        fields = item["fields"]
        line = item["line"]
        voice_id = item["id"]
        if not SLUG_RE.match(voice_id):
            errors.append(f"{relpath(path)}:{line}: id '{voice_id}' no es un slug válido")
        if voice_id in seen:
            errors.append(f"{relpath(path)}:{line}: id duplicado '{voice_id}'")
        seen.add(voice_id)
        categoria = fields.get("categoria")
        if categoria not in CATEGORIAS:
            errors.append(f"{relpath(path)}:{line}: categoría '{categoria}' no permitida")
        for key in ("titulo", "ru", "es", "audio"):
            if not isinstance(fields.get(key), str) or not fields[key].strip():
                errors.append(f"{relpath(path)}:{line}: falta '{key}'")
        audio = fields.get("audio")
        if isinstance(audio, str) and not (REPO_ROOT / audio).exists():
            errors.append(f"{relpath(path)}:{line}: audio no encontrado: {audio}")
        peso = fields.get("peso", 1.0)
        if isinstance(peso, bool) or not isinstance(peso, (int, float)) or not 0 < peso <= 1:
            errors.append(f"{relpath(path)}:{line}: peso debe estar en (0, 1]")
        item.update({
            "categoria": categoria, "titulo": fields.get("titulo"),
            "ru": fields.get("ru"), "es": fields.get("es"),
            "audio": audio, "peso": peso,
        })
    return front, voices


def upsert(values: dict[str, Any], updates: list[str]) -> str:
    cols = ", ".join(values)
    vals = ", ".join(sql_lit(v) for v in values.values())
    clause = ",\n  ".join(f"{c} = EXCLUDED.{c}" for c in updates)
    return f"INSERT INTO voice_lines ({cols})\nVALUES ({vals})\nON CONFLICT (id) DO UPDATE SET\n  {clause};"


def generate(front: dict[str, Any], voices: list[dict[str, Any]]) -> str:
    out = [
        "-- Generado por scripts/build_voices.py — NO EDITAR A MANO",
        f"-- Voz: {front.get('nombre')} | Textos: {len(voices)}",
        "-- Idempotente: ON CONFLICT (id). Lo que no esté en el .md se desactiva.",
        "",
        "BEGIN;",
        "",
    ]
    for v in sorted(voices, key=lambda x: x["id"]):
        values = {
            "id": v["id"], "categoria": v["categoria"], "titulo": v["titulo"],
            "ru": v["ru"], "es": v["es"], "audio_path": v["audio"],
            "peso": v["peso"], "activo": True, "updated_at": _Raw("now()"),
        }
        out.append(f"-- {v['id']} ({v['categoria']}) — {v['titulo']}")
        out.append(upsert(values, [
            "categoria", "titulo", "ru", "es", "audio_path", "peso", "activo", "updated_at",
        ]))
        out.append("")
    prefix = str(front.get("voice_id", "")) + "-"
    ids = [v["id"] for v in voices]
    out.append("-- Reconciliación: voces que ya no están en el .md se desactivan")
    out.append(
        "UPDATE voice_lines SET activo = FALSE, updated_at = now()\n"
        f"WHERE id LIKE '{prefix.replace(chr(39), chr(39)*2)}%' AND id NOT IN ("
        + ", ".join(sql_lit(i) for i in ids)
        + ") AND activo = TRUE;"
    )
    out.extend(["", "COMMIT;"])
    return "\n".join(out) + "\n"


class _Raw:
    def __init__(self, sql: str) -> None:
        self.sql = sql


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--stdout", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    errors: list[str] = []
    files = sorted(args.root.rglob("*.md"))
    if not files:
        errors.append(f"no hay .md en {args.root}")
    fronts: list[dict[str, Any]] = []
    all_voices: list[dict[str, Any]] = []
    for path in files:
        front, voices = parse(path, errors)
        fronts.append(front)
        all_voices.extend(voices)

    if errors:
        print(f"ERROR: {len(errors)} problema(s):", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    if args.check:
        print(f"OK: {len(all_voices)} voces, sin errores.")
        return 0

    sql = "\n".join(generate(front, all_voices) for front in fronts)
    if args.stdout:
        sys.stdout.write(sql)
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(sql, encoding="utf-8")
        print(f"OK: {args.out} escrito ({len(sql)} bytes).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
