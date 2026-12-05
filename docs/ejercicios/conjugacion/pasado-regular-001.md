---
set_id: conjugacion-pasado-regular-001
titulo: "Pasado regular — verbos en -ть"
skill: conjugacion
lang: ru
nivel: 2
tags: [pasado, a1, regular]
material: docs/materiales/Tiempos.txt
version: 1
activo: true
---

# Pasado regular

El pasado no cambia por persona: cambia por género (-л / -ла) y número (-ли).

## conj-pasado-001

- tipo: fill_blank
- orden: 1
- prompt: "Он вчера ___ (читать) книгу."
- respuestas: ["читал"]
- pista: "Masculino singular: -л."
- explicacion: "читать → он читал."

## conj-pasado-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cuál es el pasado de «работать» para «она»?"
- opciones: ["работал", "работала", "работали", "работаем"]
- correctas: ["работала"]
- explicacion: "Femenino singular: -ла."

## conj-pasado-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las formas de pasado plural."
- opciones: ["говорили", "читали", "работала", "писали", "делал"]
- correctas: ["говорили", "читали", "писали"]
- pista: "El plural del pasado termina en -ли."

## conj-pasado-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «ellos leían un libro»."
- respuestas: ["они читали книгу", "читали книгу"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: " Pasado imperfectivo: они читали."

## conj-pasado-005

- tipo: fill_blank
- orden: 5
- prompt: "Мы вчера ___ (делать) домашнюю работу."
- respuestas: ["делали"]
- pista: "Nosotros, pasado: -ли."
- explicacion: "делать → мы делали."
