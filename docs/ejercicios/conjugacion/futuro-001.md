---
set_id: conjugacion-futuro-001
titulo: "Futuro — быть + infinitivo"
skill: conjugacion
lang: ru
nivel: 2
tags: [futuro, a1, regular]
material: docs/materiales/Tiempos.txt
version: 1
activo: true
---

# Futuro — быть + infinitivo

El futuro simple se forma con буду/будешь/будет... + infinitivo.

## conj-futuro-001

- tipo: fill_blank
- orden: 1
- prompt: "Я ___ (читать) книгу вечером."
- respuestas: ["буду читать"]
- pista: "Futuro de быть + infinitivo."
- explicacion: "я буду читать."

## conj-futuro-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cómo se dice «ellos estudiarán»?"
- opciones: ["они будут учиться", "они учатся", "они учились", "они учили"]
- correctas: ["они будут учиться"]
- explicacion: "3ra plural: будут + infinitivo."

## conj-futuro-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná todas las formas del futuro de «быть»."
- opciones: ["буду", "будем", "будешь", "был", "будут"]
- correctas: ["буду", "будем", "будешь", "будут"]
- pista: "«был» es pasado, queda afuera."

## conj-futuro-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «nosotros veremos»."
- respuestas: ["мы будем смотреть"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "мы будем смотреть."

## conj-futuro-005

- tipo: fill_blank
- orden: 5
- prompt: "Она ___ (говорить) по-русски завтра."
- respuestas: ["будет говорить"]
- explicacion: "3ra singular: будет + infinitivo."