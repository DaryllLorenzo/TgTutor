---
set_id: casos-dativo-001
titulo: "Caso dativo — destinatario y necesidad"
skill: casos
lang: ru
nivel: 2
tags: [dativo, a1, casos]
material: docs/materiales/Casos gramaticales.txt
version: 1
activo: true
---

# Caso dativo — destinatario y necesidad

Responde a «¿a quién?» y se usa con dar, ayudar, necesitar.

## casos-dativo-001

- tipo: fill_blank
- orden: 1
- prompt: "Я даю книгу ___ (друг)."
- respuestas: ["другу"]
- pista: "Dativo de друг."
- explicacion: "друг → другу."

## casos-dativo-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cuál es el dativo de «мать»?"
- opciones: ["мать", "матери", "матерью", "матерям"]
- correctas: ["матери"]
- explicacion: "мать → матери."

## casos-dativo-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las formas de dativo."
- opciones: ["мне", "тебе", "ему", "я", "меня"]
- correctas: ["мне", "тебе", "ему"]
- pista: "«я» y «меня» no son dativo."

## casos-dativo-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «doy el libro a mamá»."
- respuestas: ["я даю книгу маме", "даю книгу маме"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "мама → маме (dativo)."

## casos-dativo-005

- tipo: fill_blank
- orden: 5
- prompt: "Мы помогаем ___ (отец)."
- respuestas: ["отцу"]
- explicacion: "отец → отцу."