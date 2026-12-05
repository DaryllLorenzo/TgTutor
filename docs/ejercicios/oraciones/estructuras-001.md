---
set_id: oraciones-estructuras-001
titulo: "Estructuras frecuentes — «У меня есть», presentarse"
skill: oraciones
lang: ru
nivel: 2
tags: [estructuras, a1, presentaciones]
material: docs/materiales/Estructuras frecuentes.txt
version: 1
activo: true
---

# Estructuras frecuentes

У меня есть…, Меня зовут…, Сколько тебе лет?

## orac-estructuras-001

- tipo: fill_blank
- orden: 1
- prompt: "___ меня есть брат."
- respuestas: ["У", "у"]
- pista: "Estructura de posesión: preposición + genitivo + есть."
- explicacion: "У меня есть = «yo tengo»."

## orac-estructuras-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cuál es la estructura correcta para «Tengo un perro»?"
- opciones: ["Я имею собаку", "У меня есть собака", "Меня есть собака", "У я есть собака"]
- correctas: ["У меня есть собака"]
- explicacion: "«У + genitivo + есть + nominativo» es la forma natural."

## orac-estructuras-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las oraciones gramaticalmente correctas."
- opciones: ["У меня есть книга", "У тебя есть время", "Меня зовут Анна", "Я имею книга", "У он есть машина"]
- correctas: ["У меня есть книга", "У тебя есть время", "Меня зовут Анна"]
- explicacion: "«У он» debe ser «У него»; «я имею книга» falla concordancia."

## orac-estructuras-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «Me llamo Ana»."
- respuestas: ["меня зовут анна", "меня зовут ана"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "Меня зовут + nombre en acusativo."

## orac-estructuras-005

- tipo: fill_blank
- orden: 5
- prompt: "Меня ___ Анна."
- respuestas: ["зовут"]
- explicacion: "Меня зовут… = «me llamo…» (lit. «me llaman»)."
