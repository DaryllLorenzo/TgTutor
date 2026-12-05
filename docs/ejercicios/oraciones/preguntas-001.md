---
set_id: oraciones-preguntas-001
titulo: "Palabras interrogativas"
skill: oraciones
lang: ru
nivel: 1
tags: [preguntas, a1, oraciones]
material: docs/materiales/Estructuras frecuentes.txt
version: 1
activo: true
---

# Palabras interrogativas

кто, что, где, куда, когда, почему, как, чей.

## oraciones-preguntas-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Por qué pregunta «куда»?"
- opciones: ["destino", "origen", "tiempo", "modo"]
- correctas: ["destino"]
- explicacion: "куда = ¿a dónde? (destino)."

## oraciones-preguntas-002

- tipo: fill_blank
- orden: 2
- prompt: "___ это? (quién)"
- respuestas: ["кто"]
- pista: "кто = quién."
- explicacion: "Кто это?"

## oraciones-preguntas-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las palabras interrogativas."
- opciones: ["кто", "что", "где", "это", "когда"]
- correctas: ["кто", "что", "где", "когда"]
- pista: "«это» no es interrogativa."

## oraciones-preguntas-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «¿cuándo vienes?»."
- respuestas: ["когда ты придёшь", "когда придёшь"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "когда + будущее время."

## oraciones-preguntas-005

- tipo: fill_blank
- orden: 5
- prompt: "___ ты не спишь? (por qué)"
- respuestas: ["почему"]
- explicacion: "Почему ты не спишь?"