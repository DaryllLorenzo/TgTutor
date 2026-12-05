---
set_id: oraciones-negacion-001
titulo: "Negación — не y нет"
skill: oraciones
lang: ru
nivel: 2
tags: [negacion, a1, estructuras]
material: docs/materiales/Repaso general.txt
version: 1
activo: true
---

# Negación

«не» niega al verbo; «нет» niega la existencia y va seguido de genitivo.

## orac-negacion-001

- tipo: fill_blank
- orden: 1
- prompt: "Я ___ хочу есть."
- respuestas: ["не"]
- pista: "La negación del verbo va delante."
- explicacion: "Я не хочу есть = No quiero comer."

## orac-negacion-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cómo se dice «No tengo coche»?"
- opciones: ["Я не имею машину", "У меня нет машины", "У меня не есть машина", "Я нет машину"]
- correctas: ["У меня нет машины"]
- explicacion: "У + genitivo + нет + genitivo: У меня нет машины."

## orac-negacion-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las oraciones negativas correctas."
- opciones: ["Я не знаю", "У меня нет денег", "Он не работает", "Я нет знаю", "У меня не деньги"]
- correctas: ["Я не знаю", "У меня нет денег", "Он не работает"]
- pista: "«не» con verbo; «нет» con sustantivo en genitivo."

## orac-negacion-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «No entiendo»."
- respuestas: ["я не понимаю", "не понимаю"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "не + verbo en presente: я не понимаю."

## orac-negacion-005

- tipo: fill_blank
- orden: 5
- prompt: "Он ___ читает, он пишет."
- respuestas: ["не"]
- pista: "Niega la acción del verbo."
- explicacion: "Он не читает, он пишет = No lee, escribe."
