---
set_id: verbos-frecuentes-001
titulo: "Verbos frecuentes irregulares"
skill: verbos
lang: ru
nivel: 1
tags: [irregulares, presente, a1]
material: docs/materiales/Formas personales.txt
version: 1
activo: true
---

# Verbos frecuentes irregulares

быть, мочь, хотеть, есть, дать en presente.

## verbos-frecuentes-001

- tipo: fill_blank
- orden: 1
- prompt: "Я ___ (быть) студентом."
- respuestas: ["был"]
- pista: "Pasado masc. de быть."
- explicacion: "быть → я был."

## verbos-frecuentes-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cuál es la forma de «я» para «мочь»?"
- opciones: ["могу", "можешь", "может", "можем"]
- correctas: ["могу"]
- explicacion: "мочь → я могу."

## verbos-frecuentes-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las formas de presente de «хотеть»."
- opciones: ["хочу", "хочешь", "хочет", "хотим", "хотят", "хотел"]
- correctas: ["хочу", "хочешь", "хочет", "хотим", "хотят"]
- pista: "«хотел» es pasado."

## verbos-frecuentes-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «doy»."
- respuestas: ["я даю", "даю"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "дать → я даю."

## verbos-frecuentes-005

- tipo: fill_blank
- orden: 5
- prompt: "Он ___ (есть) суп."
- respuestas: ["ест"]
- explicacion: "есть → он ест."