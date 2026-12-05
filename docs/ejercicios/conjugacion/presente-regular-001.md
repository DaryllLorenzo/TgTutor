---
set_id: conjugacion-presente-regular-001
titulo: "Presente regular — 1ra conjugación"
skill: conjugacion
lang: ru
nivel: 1
tags: [presente, a1, regular]
material: docs/materiales/tiempos-verbales.txt
version: 1
activo: true
---

# Presente regular — 1ra conjugación

Verbos en -ать/-ять, formas personales.

## conj-presente-001

- tipo: fill_blank
- orden: 1
- prompt: "Я ___ (читать) книгу."
- respuestas: ["читаю"]
- pista: "1ra persona singular de читать."
- explicacion: "читать → я читаю."

## conj-presente-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cuál es la forma correcta de «ты» para «говорить»?"
- opciones: ["говорю", "говоришь", "говорит", "говорим"]
- correctas: ["говоришь"]
- explicacion: "2da singular: -ишь."

## conj-presente-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná todas las formas personales de presente de «читать»."
- opciones: ["читаю", "читаешь", "читает", "читаем", "читаете", "читают", "читал"]
- correctas: ["читаю", "читаешь", "читает", "читаем", "читаете", "читают"]
- pista: "Son 6, el pretérito queda afuera."

## conj-presente-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «ellos leen»."
- respuestas: ["они читают"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "3ra plural: они читают."

## conj-presente-005

- tipo: fill_blank
- orden: 5
- prompt: "Мы ___ (жить) в Москве."
- respuestas: ["живём", "живем"]
- normalizar: [lower, trim, yo_to_e]
- explicacion: "жить → мы живём (ё/е indistinto en input)."
