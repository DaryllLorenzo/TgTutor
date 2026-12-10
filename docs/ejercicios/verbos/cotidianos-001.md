---
set_id: verbos-cotidianos-001
titulo: "Verbos de la rutina diaria"
skill: verbos
lang: ru
nivel: 1
tags: [rutina, verbos, vida-diaria, a1]
version: 1
activo: true
---

# Verbos de la rutina diaria

Verbos para contar tu día: levantarse, trabajar, ir y dormir.

## verbos-cotidianos-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Qué significa «вставать»?"
- opciones: ["levantarse", "acostarse", "comer", "trabajar"]
- correctas: ["levantarse"]
- explicacion: "вставать = levantarse (de la cama)."

## verbos-cotidianos-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cómo se dice «trabajar»?"
- opciones: ["работать", "учиться", "отдыхать", "гулять"]
- correctas: ["работать"]
- explicacion: "работать = trabajar; учиться = estudiar; отдыхать = descansar; гулять = pasear."

## verbos-cotidianos-003

- tipo: fill_blank
- orden: 3
- prompt: "Я ___ в школу. (ir a pie)"
- respuestas: ["иду"]
- pista: "идти → я иду."
- explicacion: "Я иду в школу = Voy a la escuela (a pie)."

## verbos-cotidianos-004

- tipo: multiple_select
- orden: 4
- prompt: "Seleccioná las formas de presente de «спать»."
- opciones: ["сплю", "спишь", "спит", "спим", "спят", "спал"]
- correctas: ["сплю", "спишь", "спит", "спим", "спят"]
- pista: "«спал» es pasado."
- explicacion: "спать → сплю, спишь, спит, спим, спите, спят."

## verbos-cotidianos-005

- tipo: free_text
- orden: 5
- prompt: "Escribí en ruso: «Trabajo en casa»."
- respuestas: ["я работаю дома", "работаю дома"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "работать → я работаю. дома = en casa."
