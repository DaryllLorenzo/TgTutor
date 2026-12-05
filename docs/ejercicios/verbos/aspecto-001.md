---
set_id: verbos-aspecto-001
titulo: "Aspecto verbal — imperfectivo vs perfectivo"
skill: verbos
lang: ru
nivel: 3
tags: [aspecto, b1, verbos]
material: docs/materiales/tiempos-verbales.txt
version: 1
activo: true
---

# Aspecto verbal

Pares читать/прочитать, писать/написать, делать/сделать.

## verbos-aspecto-001

- tipo: fill_blank
- orden: 1
- prompt: "Вчера я ___ (писать) письмо до конца."
- respuestas: ["написал"]
- pista: "Acción terminada → perfectivo."
- explicacion: "написать (perf.) → я написал."

## verbos-aspecto-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cuál es el imperfectivo de «прочитать»?"
- opciones: ["читать", "написать", "сделать", "прочитывать"]
- correctas: ["читать"]
- explicacion: "Par aspectual: читать (impf.) / прочитать (perf.)."

## verbos-aspecto-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná los verbos perfectivos."
- opciones: ["написать", "читать", "сделать", "делать", "прочитать"]
- correctas: ["написать", "сделать", "прочитать"]
- explicacion: "Prefijo + forma base = perfectivo en estos pares."

## verbos-aspecto-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «Estoy leyendo un libro» (acción en curso)."
- respuestas: ["я читаю книгу", "читаю книгу"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "Acción en curso → imperfectivo читать."

## verbos-aspecto-005

- tipo: fill_blank
- orden: 5
- prompt: "Каждый день я ___ (читать) газеты."
- respuestas: ["читаю"]
- pista: "Acción habitual → imperfectivo."
- explicacion: "Hábito → imperfectivo читать → я читаю."
