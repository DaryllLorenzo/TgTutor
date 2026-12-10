---
set_id: oraciones-frases-diarias-001
titulo: "Frases de conversación diaria"
skill: oraciones
lang: ru
nivel: 1
tags: [frases, conversacion, comunicacion, a1]
version: 1
activo: true
---

# Frases de conversación diaria

Frases típicas para saludar, pedir algo, decir que no entiendes y preguntar un precio.

## oraciones-frases-diarias-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Qué significa «Как дела?»?"
- opciones: ["¿Cómo estás?", "¿Cómo te llamas?", "¿Cuánto cuesta?", "¿Dónde vives?"]
- correctas: ["¿Cómo estás?"]
- explicacion: "Как дела? = ¿Cómo estás? / ¿Cómo te va?"

## oraciones-frases-diarias-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cómo se dice «No entiendo»?"
- opciones: ["Я не понимаю", "Я не знаю", "Я не говорю", "Я не хочу"]
- correctas: ["Я не понимаю"]
- explicacion: "понимать → я понимаю; Я не понимаю = No entiendo."

## oraciones-frases-diarias-003

- tipo: fill_blank
- orden: 3
- prompt: "___ , сколько это стоит? (disculpe)"
- respuestas: ["извините"]
- pista: "извините = disculpe / perdón (formal)."
- explicacion: "Извините, сколько это стоит? = Disculpe, ¿cuánto cuesta esto?"

## oraciones-frases-diarias-004

- tipo: multiple_choice
- orden: 4
- prompt: "¿Qué significa «Сколько это стоит?»?"
- opciones: ["¿Cuánto cuesta?", "¿Dónde está?", "¿Qué hora es?", "¿Cómo estás?"]
- correctas: ["¿Cuánto cuesta?"]
- explicacion: "сколько = cuánto; стоить = costar."

## oraciones-frases-diarias-005

- tipo: free_text
- orden: 5
- prompt: "Escribí en ruso: «No hablo ruso»."
- respuestas: ["я не говорю по-русски", "я не говорю по русски"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "говорить → я говорю. Я не говорю по-русски = No hablo ruso."
