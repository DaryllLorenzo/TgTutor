---
set_id: sufijos-verbales-001
titulo: "Sufijos verbales"
skill: sufijos
lang: ru
nivel: 2
tags: [sufijos, verbos, aspecto, a2]
material: docs/materiales/Sufijos.txt
version: 1
activo: true
en_practica: false
---

# Sufijos verbales

Sufijos que forman verbos y que construyen la pareja perfectivo / imperfectivo.

## sufijos-verbales-001

- tipo: fill_blank
- orden: 1
- prompt: "рисунок → ___ (dibujar)"
- respuestas: ["рисовать"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El sufijo -ова- forma verbos a partir de sustantivos."
- explicacion: "рисунок (dibujo) → рисовать (dibujar)."

## sufijos-verbales-002

- tipo: fill_blank
- orden: 2
- prompt: "рассказать → ___ (contar, imperfectivo)"
- respuestas: ["рассказывать"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El imperfectivo de рассказать se forma con -ыва-."
- explicacion: "рассказать (contar, perf.) → рассказывать (contar, imperf.)."

## sufijos-verbales-003

- tipo: multiple_choice
- orden: 3
- prompt: "¿Qué sufijo forma el imperfectivo de «записать»?"
- opciones: ["-ыва-", "-ова-", "-и-", "-а-"]
- correctas: ["-ыва-"]
- explicacion: "записать → записывать: -ыва- marca la acción repetida o continua."

## sufijos-verbales-004

- tipo: free_text
- orden: 4
- prompt: "Escribí el verbo a partir de «ужин» (cena)."
- respuestas: ["ужинать"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "ужин → ужинать (cenar), con -а-."

## sufijos-verbales-005

- tipo: fill_blank
- orden: 5
- prompt: "сухой → ___ (secar)"
- respuestas: ["сушить"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El sufijo -и- forma verbos a partir de adjetivos."
- explicacion: "сухой (seco) → сушить (secar)."

## sufijos-verbales-006

- tipo: multiple_select
- orden: 6
- prompt: "Seleccioná los verbos formados con -ова- / -ева-."
- opciones: ["рисовать", "горевать", "записывать", "ужинать", "сушить"]
- correctas: ["рисовать", "горевать"]
- pista: "-ива-/-ыва- forman imperfectivos; -а-/-я- e -и- son otros sufijos."
- explicacion: "рисовать (-ова-) y горевать (-ева-) llevan ese sufijo; записывать lleva -ыва-, ужинать -а- y сушить -и-."
