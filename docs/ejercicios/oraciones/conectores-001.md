---
set_id: oraciones-conectores-001
titulo: "Conectores frecuentes"
skill: oraciones
lang: ru
nivel: 2
tags: [conectores, a2, oraciones]
material: docs/materiales/Estructuras frecuentes.txt
version: 1
activo: true
---

# Conectores frecuentes

и, а, но, потому что, поэтому, чтобы, если.

## oraciones-conectores-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Qué expresa «но»?"
- opciones: ["contraste", "causa", "finalidad", "condición"]
- correctas: ["contraste"]
- explicacion: "но = pero (contraste)."

## oraciones-conectores-002

- tipo: fill_blank
- orden: 2
- prompt: "Я учу русский, ___ это интересно. (porque)"
- respuestas: ["потому что"]
- pista: "потому что = porque."
- explicacion: "потому что introduce la causa."

## oraciones-conectores-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná los conectores."
- opciones: ["и", "но", "потому что", "чтобы", "очень"]
- correctas: ["и", "но", "потому что", "чтобы"]
- pista: "«очень» es adverbio, no conector."

## oraciones-conectores-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «si tengo tiempo, iré»."
- respuestas: ["если у меня есть время, я пойду", "если есть время, я пойду"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "если = si (condición)."

## oraciones-conectores-005

- tipo: fill_blank
- orden: 5
- prompt: "Мы пошли в парк, ___ гулять. (para)"
- respuestas: ["чтобы"]
- explicacion: "чтобы = para que (finalidad)."