---
set_id: sufijos-extranjeros-001
titulo: "Sufijos de origen extranjero"
skill: sufijos
lang: ru
nivel: 2
tags: [sufijos, prestamos, formacion-de-palabras, a2]
material: docs/materiales/Sufijos.txt
version: 1
activo: true
en_practica: false
---

# Sufijos de origen extranjero

Sufijos productivos en préstamos: acción, proceso, agente e instrumento.

## sufijos-extranjeros-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Qué sufijo forma «приватизация» (privatización)?"
- opciones: ["-изация", "-изм", "-ор", "-тель"]
- correctas: ["-изация"]
- explicacion: "приватизировать → приватизация: -изация forma sustantivos de proceso a partir de verbos en -ировать."

## sufijos-extranjeros-002

- tipo: fill_blank
- orden: 2
- prompt: "телефон → ___ (telefonear)"
- respuestas: ["телефонировать"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El sufijo -ирова- forma verbos a partir de sustantivos extranjeros."
- explicacion: "телефон (teléfono) → телефонировать (telefonear)."

## sufijos-extranjeros-003

- tipo: fill_blank
- orden: 3
- prompt: "активный → ___ (activar)"
- respuestas: ["активировать"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "активный (activo) → активировать (activar)."

## sufijos-extranjeros-004

- tipo: multiple_choice
- orden: 4
- prompt: "«ревизор» (revisor) se forma con el sufijo…"
- opciones: ["-ор", "-тель", "-чик", "-ист"]
- correctas: ["-ор"]
- explicacion: "ревизовать → ревизор: -ор forma agentes o instrumentos de origen latino o francés."

## sufijos-extranjeros-005

- tipo: free_text
- orden: 5
- prompt: "Escribí el sustantivo de acción de «модернизировать» (modernizar)."
- respuestas: ["модернизация"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "модернизировать → модернизация (modernización), con -изация."

## sufijos-extranjeros-006

- tipo: multiple_select
- orden: 6
- prompt: "Seleccioná los sustantivos formados con el sufijo -изм."
- opciones: ["марксизм", "туризм", "организация", "футболист", "активировать"]
- correctas: ["марксизм", "туризм"]
- pista: "-изм designa doctrinas, sistemas, movimientos o tendencias."
- explicacion: "марксизм y туризм llevan -изм; организация lleva -ация, футболист -ист y активировать es un verbo en -ирова-."
