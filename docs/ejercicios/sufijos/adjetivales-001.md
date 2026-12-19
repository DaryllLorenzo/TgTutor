---
set_id: sufijos-adjetivales-001
titulo: "Sufijos adjetivales"
skill: sufijos
lang: ru
nivel: 2
tags: [sufijos, adjetivos, formacion-de-palabras, a2]
material: docs/materiales/Sufijos.txt
version: 1
activo: true
en_practica: false
---

# Sufijos adjetivales

Sufijos que forman adjetivos de relación, posesión, abundancia o cualidad.

## sufijos-adjetivales-001

- tipo: fill_blank
- orden: 1
- prompt: "лес → ___ (forestal)"
- respuestas: ["лесной"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El sufijo -н- forma adjetivos de relación."
- explicacion: "лес (bosque) → лесной (forestal)."

## sufijos-adjetivales-002

- tipo: fill_blank
- orden: 2
- prompt: "Москва → ___ (moscovita)"
- respuestas: ["московский"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El sufijo -ск- forma adjetivos de lugares."
- explicacion: "Москва (Moscú) → московский (moscovita)."

## sufijos-adjetivales-003

- tipo: multiple_choice
- orden: 3
- prompt: "¿Qué sufijo hay en «счастливый» (feliz)?"
- opciones: ["-лив-", "-ист-", "-чат-", "-н-"]
- correctas: ["-лив-"]
- explicacion: "счастье → счастливый: -лив- indica tendencia o inclinación."

## sufijos-adjetivales-004

- tipo: fill_blank
- orden: 4
- prompt: "камень → ___ (pedregoso)"
- respuestas: ["каменистый"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El sufijo -ист- indica abundancia de algo."
- explicacion: "камень (piedra) → каменистый (pedregoso)."

## sufijos-adjetivales-005

- tipo: multiple_choice
- orden: 5
- prompt: "«жизненный» (vital) se forma con el sufijo…"
- opciones: ["-енн-", "-онн-", "-ск-", "-ов-"]
- correctas: ["-енн-"]
- explicacion: "жизнь → жизненный: -енн- forma adjetivos de relación o cualidad."

## sufijos-adjetivales-006

- tipo: free_text
- orden: 6
- prompt: "Escribí el adjetivo de relación de «революция» (revolución)."
- respuestas: ["революционный"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "революция → революционный (revolucionario), con -онн-."
