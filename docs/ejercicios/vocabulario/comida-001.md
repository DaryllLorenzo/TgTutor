---
set_id: vocabulario-comida-001
titulo: "Comida y bebida"
skill: vocabulario
lang: ru
nivel: 1
tags: [comida, bebida, restaurante, a1]
version: 1
activo: true
---

# Comida y bebida

Vocabulario básico para pedir en un café, comprar en el mercado y hablar de lo que comes.

## vocabulario-comida-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Qué significa «вода»?"
- opciones: ["agua", "pan", "leche", "té"]
- correctas: ["agua"]
- explicacion: "вода = agua."

## vocabulario-comida-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cómo se dice «pan»?"
- opciones: ["хлеб", "сыр", "мясо", "суп"]
- correctas: ["хлеб"]
- explicacion: "хлеб = pan; сыр = queso; мясо = carne; суп = sopa."

## vocabulario-comida-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las bebidas."
- opciones: ["вода", "чай", "кофе", "хлеб", "молоко"]
- correctas: ["вода", "чай", "кофе", "молоко"]
- pista: "«хлеб» es pan, no bebida."
- explicacion: "вода (agua), чай (té), кофе (café) y молоко (leche) son bebidas."

## vocabulario-comida-004

- tipo: fill_blank
- orden: 4
- prompt: "Я пью ___ . (té)"
- respuestas: ["чай"]
- pista: "пить → я пью. чай no cambia aquí."
- explicacion: "Я пью чай = Yo bebo té."

## vocabulario-comida-005

- tipo: free_text
- orden: 5
- prompt: "Escribí en ruso: «Quiero café»."
- respuestas: ["я хочу кофе", "хочу кофе"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "хотеть → я хочу. кофе es indeclinable: я хочу кофе."
