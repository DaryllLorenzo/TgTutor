---
set_id: sufijos-adverbiales-001
titulo: "Sufijos adverbiales"
skill: sufijos
lang: ru
nivel: 2
tags: [sufijos, adverbios, a2]
material: docs/materiales/Sufijos.txt
version: 1
activo: true
en_practica: false
---

# Sufijos adverbiales

Sufijos que forman adverbios de modo y de cantidad a partir de adjetivos.

## sufijos-adverbiales-001

- tipo: fill_blank
- orden: 1
- prompt: "хороший → ___ (bien)"
- respuestas: ["хорошо"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El sufijo -о forma adverbios a partir de adjetivos."
- explicacion: "хороший (bueno) → хорошо (bien)."

## sufijos-adverbiales-002

- tipo: fill_blank
- orden: 2
- prompt: "русский → ___ (en ruso)"
- respuestas: ["по-русски", "по русски"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El adverbio de modo lleva el prefijo по- y el sufijo -ски."
- explicacion: "русский (ruso) → по-русски (en ruso)."

## sufijos-adverbiales-003

- tipo: multiple_choice
- orden: 3
- prompt: "¿Qué sufijo hay en «по-волчьи» (como un lobo)?"
- opciones: ["-ьи", "-ски", "-цки", "-о"]
- correctas: ["-ьи"]
- explicacion: "волчий → по-волчьи: -ьи forma adverbios a partir de adjetivos posesivos."

## sufijos-adverbiales-004

- tipo: free_text
- orden: 4
- prompt: "Escribí el adverbio de modo de «немецкий» (alemán): «en alemán»."
- respuestas: ["по-немецки", "по немецки"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "немецкий → по-немецки (en alemán), con -цки."

## sufijos-adverbiales-005

- tipo: multiple_choice
- orden: 5
- prompt: "«поздно» (tarde) se forma con el sufijo…"
- opciones: ["-о", "-ски", "-ьи", "-и"]
- correctas: ["-о"]
- explicacion: "поздний → поздно: -о forma adverbios de modo o de grado."

## sufijos-adverbiales-006

- tipo: fill_blank
- orden: 6
- prompt: "дружеский → ___ (amistosamente)"
- respuestas: ["по-дружески", "по дружески"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "Se usa el prefijo по- con el sufijo -ски."
- explicacion: "дружеский (amistoso) → по-дружески (amistosamente)."
