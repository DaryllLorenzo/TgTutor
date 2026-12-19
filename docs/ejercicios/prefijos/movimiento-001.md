---
set_id: prefijos-movimiento-001
titulo: "Prefijos de movimiento: entrar, salir, subir, bajar"
skill: prefijos
lang: ru
nivel: 2
tags: [prefijos, movimiento, verbos, a2]
material: docs/materiales/Prefijos.txt
version: 1
activo: true
en_practica: false
---

# Prefijos de movimiento

в-, вы-, вз-, с-, у-, при- y el verbo -бежать como modelo.

## prefijos-movimiento-001

- tipo: fill_blank
- orden: 1
- prompt: "Completá el prefijo: ___бежать (entrar corriendo)"
- respuestas: ["в"]
- pista: "в- indica movimiento hacia adentro."
- explicacion: "вбежать (entrar corriendo): в- + бежать."

## prefijos-movimiento-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Qué significa «выбежать»?"
- opciones: ["salir corriendo", "entrar corriendo", "subir corriendo", "bajar corriendo"]
- correctas: ["salir corriendo"]
- explicacion: "вы- indica movimiento hacia afuera: выбежать (salir corriendo)."

## prefijos-movimiento-003

- tipo: fill_blank
- orden: 3
- prompt: "Completá el prefijo: ___бежать по лестнице вверх (subir corriendo)"
- respuestas: ["вз"]
- pista: "вз- indica movimiento hacia arriba."
- explicacion: "взбежать (subir corriendo): вз- + бежать."

## prefijos-movimiento-004

- tipo: multiple_choice
- orden: 4
- prompt: "¿Qué prefijo indica movimiento hacia abajo?"
- opciones: ["с-", "в-", "вз-", "при-"]
- correctas: ["с-"]
- explicacion: "с- indica movimiento hacia abajo: сбежать (bajar corriendo)."

## prefijos-movimiento-005

- tipo: fill_blank
- orden: 5
- prompt: "Он ___бежал из дома. (huyó / escapó de casa)"
- respuestas: ["у"]
- pista: "у- indica alejamiento o salida."
- explicacion: "убежать (huir, escaparse): у- + бежать."

## prefijos-movimiento-006

- tipo: free_text
- orden: 6
- prompt: "Escribí en ruso el verbo «llegar corriendo»."
- respuestas: ["прибежать"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "при- indica acercamiento o llegada."
- explicacion: "прибежать (llegar corriendo): при- + бежать."
