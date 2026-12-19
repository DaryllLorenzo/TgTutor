---
set_id: sufijos-apreciativos-001
titulo: "Sufijos de tamaño y valoración"
skill: sufijos
lang: ru
nivel: 2
tags: [sufijos, diminutivos, aumentativos, a2]
material: docs/materiales/Sufijos.txt
version: 1
activo: true
en_practica: false
---

# Sufijos de tamaño y valoración

Diminutivos, aumentativos y matices afectivos o despectivos.

## sufijos-apreciativos-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Qué significa «домик»?"
- opciones: ["casita", "casona", "casero", "casa"]
- correctas: ["casita"]
- explicacion: "дом → домик: -ик es un diminutivo."

## sufijos-apreciativos-002

- tipo: fill_blank
- orden: 2
- prompt: "дом → ___ (casona)"
- respuestas: ["домище"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El aumentativo se forma con -ищ-."
- explicacion: "дом (casa) → домище (casona)."

## sufijos-apreciativos-003

- tipo: fill_blank
- orden: 3
- prompt: "гриб → ___ (honguito)"
- respuestas: ["грибок"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "Tras consonante dura se usa -ок."
- explicacion: "гриб (hongo) → грибок (honguito)."

## sufijos-apreciativos-004

- tipo: multiple_choice
- orden: 4
- prompt: "¿Qué sufijo añade un matiz despectivo o de inferioridad?"
- opciones: ["-ишк-", "-ищ-", "-ик", "-ин(а)"]
- correctas: ["-ишк-"]
- explicacion: "-ишк- es diminutivo despectivo: город → городишко (ciudaducha)."

## sufijos-apreciativos-005

- tipo: free_text
- orden: 5
- prompt: "Escribí el aumentativo de «голос» (voz) con el sufijo -ин(а)."
- respuestas: ["голосина"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "голос → голосина (vozarrón)."

## sufijos-apreciativos-006

- tipo: multiple_select
- orden: 6
- prompt: "Seleccioná las palabras con sufijo diminutivo (-ик, -ок / -ек)."
- opciones: ["столик", "кусочек", "домище", "городишко", "силища"]
- correctas: ["столик", "кусочек"]
- pista: "Los diminutivos indican tamaño pequeño; -ище y -ища son aumentativos."
- explicacion: "столик (-ик) y кусочек (-ек) son diminutivos; домище y силища son aumentativos, y городишко es diminutivo despectivo con -ишк-."
