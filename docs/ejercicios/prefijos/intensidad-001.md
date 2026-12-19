---
set_id: prefijos-intensidad-001
titulo: "Prefijos de intensidad y origen extranjero"
skill: prefijos
lang: ru
nivel: 2
tags: [prefijos, intensidad, prestamos, a2]
material: docs/materiales/Prefijos.txt
version: 1
activo: true
en_practica: false
---

# Prefijos de intensidad y origen extranjero

а-, архи-, супер-, ультра-, де-/дез- y la ortografía de -з / -с.

## prefijos-intensidad-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Qué significa «архимиллионер»?"
- opciones: ["archimillonario", "antimillonario", "supermillonario", "ultramillonario"]
- correctas: ["archimillonario"]
- explicacion: "архи- indica grado extremo o superior: архимиллионер."

## prefijos-intensidad-002

- tipo: fill_blank
- orden: 2
- prompt: "Completá el prefijo: ___современный (ultramoderno)"
- respuestas: ["супер"]
- pista: "супер- indica grado máximo."
- explicacion: "суперсовременный (ultramoderno): супер- + современный."

## prefijos-intensidad-003

- tipo: fill_blank
- orden: 3
- prompt: "Completá el prefijo: ___секретный (ultrasecreto)"
- respuestas: ["ультра"]
- pista: "ультра- indica extremo, más allá de lo normal."
- explicacion: "ультрасекретный (ultrasecreto): ультра- + секретный."

## prefijos-intensidad-004

- tipo: multiple_choice
- orden: 4
- prompt: "¿Qué prefijo indica inversión o eliminación?"
- opciones: ["де- / дез-", "а-", "анти-", "контр-"]
- correctas: ["де- / дез-"]
- explicacion: "де-/дез- indican inversión o eliminación: дезориентация (desorientación)."

## prefijos-intensidad-005

- tipo: free_text
- orden: 5
- prompt: "Escribí en ruso el adjetivo «sin voz»."
- respuestas: ["безголосый"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "Ante la consonante sonora г se escribe без-."
- explicacion: "безголосый (sin voz): без- + голос + -ый."

## prefijos-intensidad-006

- tipo: multiple_select
- orden: 6
- prompt: "Seleccioná las palabras con prefijo de origen extranjero."
- opciones: ["антивирус", "суперсовременный", "прибежать", "дезориентация", "дочитать"]
- correctas: ["антивирус", "суперсовременный", "дезориентация"]
- pista: "анти-, супер- y дез- son prefijos de origen extranjero."
- explicacion: "антивирус, суперсовременный y дезориентация usan prefijos extranjeros; прибежать y дочитать usan prefijos eslavos de dirección y aspecto."
