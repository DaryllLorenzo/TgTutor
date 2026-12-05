---
set_id: casos-genitivo-001
titulo: "Genitivo — ausencia y posesión"
skill: casos
lang: ru
nivel: 2
tags: [genitivo, a1, posesion]
material: docs/materiales/Casos gramaticales.txt
version: 1
activo: true
---

# Genitivo

Tras «нет» y para posesión, el sustantivo va en genitivo.

## casos-genitivo-001

- tipo: fill_blank
- orden: 1
- prompt: "У меня нет ___ (книга)."
- respuestas: ["книги"]
- pista: "Tras нет, el femenino -а pasa a -ы."
- explicacion: "книга → книги en genitivo singular."

## casos-genitivo-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cuál es el genitivo de «машина»?"
- opciones: ["машина", "машины", "машине", "машину"]
- correctas: ["машины"]
- explicacion: "Genitivo femenino singular: -ы."

## casos-genitivo-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las formas en genitivo singular."
- opciones: ["книги", "брата", "машины", "книгу", "столу", "сестры"]
- correctas: ["книги", "брата", "машины", "сестры"]
- pista: "Masculino -а, femenino -ы / -и."

## casos-genitivo-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «No tengo tiempo»."
- respuestas: ["у меня нет времени", "нет времени"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "время → времени en genitivo tras нет."

## casos-genitivo-005

- tipo: fill_blank
- orden: 5
- prompt: "Это дом ___ (брат)."
- respuestas: ["брата"]
- pista: "Posesión: «la casa del hermano»."
- explicacion: "брат → брата en genitivo singular."
