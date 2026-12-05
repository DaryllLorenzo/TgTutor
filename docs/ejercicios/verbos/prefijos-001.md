---
set_id: verbos-prefijos-001
titulo: "Verbos de movimiento con prefijos"
skill: verbos
lang: ru
nivel: 2
tags: [movimiento, prefijos, a1]
material: docs/materiales/Localizaciones.txt
version: 1
activo: true
---

# Verbos de movimiento con prefijos

Prefijos como по-, при-, у-, пере- cambian el sentido del verbo.

## verbos-prefijos-001

- tipo: fill_blank
- orden: 1
- prompt: "Он ___ (прийти) домой."
- respuestas: ["пришёл", "пришел"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "при- + идти (llegar)."
- explicacion: "Он пришёл домой."

## verbos-prefijos-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Qué significa «войти»?"
- opciones: ["entrar", "salir", "venir", "irse"]
- correctas: ["entrar"]
- explicacion: "в- + идти = entrar."

## verbos-prefijos-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná los verbos de movimiento con prefijo."
- opciones: ["пойти", "прийти", "уйти", "читать", "перейти"]
- correctas: ["пойти", "прийти", "уйти", "перейти"]
- pista: "«читать» no es de movimiento."

## verbos-prefijos-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «salí de casa»."
- respuestas: ["я вышел из дома", "вышел из дома"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "выйти → я вышел."

## verbos-prefijos-005

- tipo: fill_blank
- orden: 5
- prompt: "Мы ___ (перейти) улицу."
- respuestas: ["перешли"]
- explicacion: "пере- + идти = cruzar."