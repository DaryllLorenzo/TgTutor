---
set_id: verbos-movimiento-001
titulo: "Verbos de movimiento — идти / ехать"
skill: verbos
lang: ru
nivel: 3
tags: [movimiento, a1, aspecto]
material: docs/materiales/Tiempos.txt
version: 1
activo: true
---

# Verbos de movimiento

идти = ir a pie; ехать = ir en vehículo. ходить / ездить indican movimiento habitual o de ida y vuelta.

## verbos-movimiento-001

- tipo: fill_blank
- orden: 1
- prompt: "Сейчас я ___ (идти) в университет."
- respuestas: ["иду"]
- pista: "1ra persona singular de идти en presente."
- explicacion: "идти → я иду."

## verbos-movimiento-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Qué verbo usar para «ir en coche ahora»?"
- opciones: ["идти", "ехать", "ходить", "ездить"]
- correctas: ["ехать"]
- explicacion: "ехать = ir en vehículo en un momento concreto."

## verbos-movimiento-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná los verbos de movimiento imperfectivos."
- opciones: ["идти", "ехать", "ходить", "ездить", "прийти", "поехать"]
- correctas: ["идти", "ехать", "ходить", "ездить"]
- pista: "Los perfectivos son прийти y поехать."

## verbos-movimiento-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «Yo voy a la tienda a pie»."
- respuestas: ["я иду в магазин", "иду в магазин"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "A pie en presente → идти: я иду в магазин."

## verbos-movimiento-005

- tipo: fill_blank
- orden: 5
- prompt: "Каждый день он ___ (ходить) на работу."
- respuestas: ["ходит"]
- pista: "Hábito: ходить, 3ra persona singular."
- explicacion: "ходить → он ходит."
