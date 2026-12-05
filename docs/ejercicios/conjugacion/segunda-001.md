---
set_id: conjugacion-segunda-001
titulo: "2da conjugación — verbos en -ить"
skill: conjugacion
lang: ru
nivel: 2
tags: [presente, a1, segunda-conjugacion]
material: docs/materiales/Formas personales.txt
version: 1
activo: true
---

# 2da conjugación — verbos en -ить

Formas personales de hablar, учить, любить, смотреть, видеть.

## conj-segunda-001

- tipo: fill_blank
- orden: 1
- prompt: "Я ___ (говорить) по-русски."
- respuestas: ["говорю"]
- pista: "1ra singular de говорить."
- explicacion: "говорить → я говорю."

## conj-segunda-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cuál es la forma de «ты» para «учить»?"
- opciones: ["учишь", "учит", "учим", "учат"]
- correctas: ["учишь"]
- explicacion: "2da singular: -ишь."

## conj-segunda-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná todas las formas de presente de «любить»."
- opciones: ["люблю", "любишь", "любит", "любим", "любите", "любят", "любил"]
- correctas: ["люблю", "любишь", "любит", "любим", "любите", "любят"]
- pista: "Son 6; «любил» es pasado."

## conj-segunda-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «ellos ven»."
- respuestas: ["они видят"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "видеть → они видят."

## conj-segunda-005

- tipo: fill_blank
- orden: 5
- prompt: "Мы ___ (смотреть) фильм."
- respuestas: ["смотрим"]
- explicacion: "смотреть → мы смотрим."