---
set_id: <skill>-<slug>-NNN          # ej: casos-acusativo-001 (único global)
titulo: "Título legible del set"
skill: <conjugacion|casos|verbos|vocabulario|oraciones|genero|plural>
lang: ru
nivel: 1                            # 1..5
tags: [tag1, tag2]
material: docs/materiales/<archivo>.txt   # opcional
version: 1
activo: true
en_practica: true                   # false = sólo por comando propio (no /practicar)
---

# Título del set

Descripción breve para humanos (el parser la ignora).

<!--
  CHEAT SHEET — los 4 tipos permitidos.

  fill_blank      → prompt con ___ + respuestas: [..]
  multiple_choice → opciones: [..] + correctas: [una sola]
  multiple_select → opciones: [..] + correctas: [una o más]
  free_text       → respuestas: [..] + normalizar: [..]

  Campos comunes a todos: tipo, orden, prompt, pista?, explicacion?, nivel?, tags?, activo?, en_practica?
  IDs: slug único global, prefijado con el set (ej: conj-presente-001).
  orden: entero único dentro del set.
-->

## <prefijo>-001

- tipo: fill_blank
- orden: 1
- prompt: "Texto con ___ (lema entre paréntesis)."
- respuestas: ["respuesta"]
- pista: "opcional"
- explicacion: "opcional"

## <prefijo>-002

- tipo: multiple_choice
- orden: 2
- prompt: "Pregunta de opción única."
- opciones: ["a", "b", "c", "d"]
- correctas: ["b"]                  # exactamente 1, debe matchear opciones
- explicacion: "opcional"

## <prefijo>-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná todas las que cumplan X."
- opciones: ["a", "b", "c", "d", "e"]
- correctas: ["a", "c", "e"]        # ≥1, todas dentro de opciones

## <prefijo>-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «frase»."
- respuestas: ["variante 1", "variante 2"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "opcional"
