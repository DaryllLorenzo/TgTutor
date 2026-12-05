---
set_id: vocabulario-compras-001
titulo: "Compras y tiendas — vocabulario básico"
skill: vocabulario
lang: ru
nivel: 1
tags: [compras, a1, lexico]
material: docs/materiales/Compras.txt
version: 1
activo: true
---

# Compras y tiendas

магазин, деньги, цена, купить, сколько стоит.

## vocab-compras-001

- tipo: fill_blank
- orden: 1
- prompt: "___ стоит хлеб?"
- respuestas: ["Сколько", "сколько"]
- pista: "Pregunta por precio."
- explicacion: "Сколько стоит…? = «¿Cuánto cuesta…?»."

## vocab-compras-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Qué significa «магазин»?"
- opciones: ["dinero", "tienda", "precio", "pan"]
- correctas: ["tienda"]
- explicacion: "магазин = tienda."

## vocab-compras-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná palabras relacionadas con compras."
- opciones: ["магазин", "деньги", "цена", "купить", "собака", "книга"]
- correctas: ["магазин", "деньги", "цена", "купить"]

## vocab-compras-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «Quiero comprar pan»."
- respuestas: ["я хочу купить хлеб", "хочу купить хлеб"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "хочу + infinitivo купить + objeto хлеб."

## vocab-compras-005

- tipo: fill_blank
- orden: 5
- prompt: "У меня нет ___ (деньги)."
- respuestas: ["денег"]
- pista: "Genitivo plural de деньги."
- explicacion: "Tras «нет» → genitivo: денег."
