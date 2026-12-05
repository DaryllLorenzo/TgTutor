---
set_id: vocabulario-universidad-001
titulo: "Universidad — vocabulario básico"
skill: vocabulario
lang: ru
nivel: 1
tags: [universidad, a1, lexico]
version: 1
activo: true
---

# Universidad

студент, профессор, лекция, экзамен, университет, изучать.

## vocab-universidad-001

- tipo: fill_blank
- orden: 1
- prompt: "Я изучаю ___ (русский) язык."
- respuestas: ["русский"]
- pista: "«Idioma ruso»: el adjetivo concuerda con «язык» (masculino)."
- explicacion: "русский язык = idioma ruso."

## vocab-universidad-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Qué significa «университет»?"
- opciones: ["universidad", "escuela", "libro", "profesor"]
- correctas: ["universidad"]
- explicacion: "университет = universidad."

## vocab-universidad-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná palabras relacionadas con la universidad."
- opciones: ["студент", "профессор", "лекция", "экзамен", "магазин", "собака"]
- correctas: ["студент", "профессор", "лекция", "экзамен"]
- pista: "Descartá «tienda» y «perro»."

## vocab-universidad-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «Estudio ruso en la universidad»."
- respuestas: ["я изучаю русский язык в университете", "изучаю русский в университете"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "изучать + acusativo + в + preposicional."

## vocab-universidad-005

- tipo: fill_blank
- orden: 5
- prompt: "На ___ (лекция) мы говорили о грамматике."
- respuestas: ["лекции"]
- pista: "Después de «на» con lugar de acción: preposicional."
- explicacion: "лекция → лекции en preposicional singular."
