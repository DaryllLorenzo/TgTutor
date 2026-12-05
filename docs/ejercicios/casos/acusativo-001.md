---
set_id: casos-acusativo-001
titulo: "Acusativo — objeto directo"
skill: casos
lang: ru
nivel: 2
tags: [acusativo, a1, objeto-directo]
material: docs/materiales/casos-gramaticales.txt
version: 1
activo: true
---

# Acusativo — objeto directo

Femenino -а→-у; masculino inanimado = nominativo; animado -∅→-а.

## casos-acusativo-001

- tipo: fill_blank
- orden: 1
- prompt: "Я читаю ___ (книга)."
- respuestas: ["книгу"]
- pista: "книга es femenino: -а → -у."
- explicacion: "Acusativo fem. sing. de книга = книгу."

## casos-acusativo-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cuál es el acusativo de «машина»?"
- opciones: ["машина", "машины", "машину", "машине"]
- correctas: ["машину"]
- explicacion: "Fem. -а → -у en acusativo."

## casos-acusativo-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las formas en acusativo femenino singular."
- opciones: ["книгу", "машину", "сестру", "книга", "стол", "брата"]
- correctas: ["книгу", "машину", "сестру"]
- explicacion: "Fem. sing. acusativo termina en -у/-ю. «брата» es masc. animado."

## casos-acusativo-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «Veo a Anna»."
- respuestas: ["я вижу анну", "вижу анну"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "Анна (fem. animada) → Анну en acusativo."

## casos-acusativo-005

- tipo: fill_blank
- orden: 5
- prompt: "Он видит ___ (брат)."
- respuestas: ["брата"]
- pista: "Masculino animado: -∅ → -а."
- explicacion: "брат → брата (acusativo masc. animado)."
