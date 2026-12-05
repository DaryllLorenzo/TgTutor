---
set_id: casos-preposicional-001
titulo: "Caso preposicional — ubicación y tema"
skill: casos
lang: ru
nivel: 2
tags: [preposicional, a1, casos]
material: docs/materiales/Casos gramaticales.txt
version: 1
activo: true
---

# Caso preposicional — ubicación y tema

Se usa con в/на para dónde y con о/об para «sobre un tema».

## casos-preposicional-001

- tipo: fill_blank
- orden: 1
- prompt: "Я живу ___ Москве."
- respuestas: ["в москве"]
- pista: "Ubicación: в + preposicional."
- explicacion: "в Москве."

## casos-preposicional-002

- tipo: multiple_choice
- orden: 2
- prompt: "«На столе» (sobre la mesa) usa el caso…"
- opciones: ["винительный", "предложный", "родительный", "дательный"]
- correctas: ["предложный"]
- explicacion: "на + preposicional para ubicación."

## casos-preposicional-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las frases con preposicional correcto."
- opciones: ["в школе", "в школу", "на работе", "на работу", "о книге"]
- correctas: ["в школе", "на работе", "о книге"]
- pista: "«в школу» y «на работу» son acusativo (dirección)."

## casos-preposicional-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «pienso en ti»."
- respuestas: ["я думаю о тебе"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "думать о + preposicional."

## casos-preposicional-005

- tipo: fill_blank
- orden: 5
- prompt: "Мы говорим ___ (фильм)."
- respuestas: ["о фильме"]
- explicacion: "фильм → о фильме."