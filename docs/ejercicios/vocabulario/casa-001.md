---
set_id: vocabulario-casa-001
titulo: "La casa y los muebles"
skill: vocabulario
lang: ru
nivel: 1
tags: [casa, muebles, a1]
material: docs/materiales/Repaso general.txt
version: 1
activo: true
---

# La casa y los muebles

Habitaciones, muebles y objetos del hogar.

## vocabulario-casa-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Qué significa «кухня»?"
- opciones: ["cocina", "sala", "baño", "dormitorio"]
- correctas: ["cocina"]
- explicacion: "кухня = cocina."

## vocabulario-casa-002

- tipo: fill_blank
- orden: 2
- prompt: "Я сплю в ___ . (dormitorio)"
- respuestas: ["спальне"]
- pista: "Спальня → в спальне."
- explicacion: "в спальне."

## vocabulario-casa-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná los muebles."
- opciones: ["стол", "стул", "кровать", "окно", "шкаф"]
- correctas: ["стол", "стул", "кровать", "шкаф"]
- pista: "«окно» es ventana, no mueble."

## vocabulario-casa-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «la casa es grande»."
- respuestas: ["дом большой"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "дом большой."

## vocabulario-casa-005

- tipo: multiple_choice
- orden: 5
- prompt: "¿Cómo se dice «nevera»?"
- opciones: ["холодильник", "телевизор", "диван", "лампа"]
- correctas: ["холодильник"]
- explicacion: "холодильник = nevera."