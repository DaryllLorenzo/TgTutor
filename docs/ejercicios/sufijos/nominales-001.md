---
set_id: sufijos-nominales-001
titulo: "Sufijos nominales: agente, acción y doctrina"
skill: sufijos
lang: ru
nivel: 2
tags: [sufijos, sustantivos, formacion-de-palabras, a2]
material: docs/materiales/Sufijos.txt
version: 1
activo: true
en_practica: false
---

# Sufijos nominales

Sufijos que forman sustantivos de persona, instrumento, acción o doctrina.

## sufijos-nominales-001

- tipo: fill_blank
- orden: 1
- prompt: "мечтать → ___ (soñador)"
- respuestas: ["мечтатель"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "El sufijo -тель forma agentes a partir de verbos."
- explicacion: "мечтать (soñar) → мечтатель (soñador)."

## sufijos-nominales-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Qué sufijo forma «переводчик» (traductor)?"
- opciones: ["-чик", "-щик", "-тель", "-ец"]
- correctas: ["-чик"]
- explicacion: "переводить → переводчик: -чик se usa tras д, т, з, с, ж."

## sufijos-nominales-003

- tipo: fill_blank
- orden: 3
- prompt: "камень → ___ (albañil)"
- respuestas: ["каменщик"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- pista: "Tras consonante distinta de д, т, з, с, ж se escribe -щик."
- explicacion: "камень (piedra) → каменщик (albañil)."

## sufijos-nominales-004

- tipo: multiple_choice
- orden: 4
- prompt: "«строительство» (construcción) se forma con el sufijo…"
- opciones: ["-ств(о)", "-к(а)", "-ец", "-ун"]
- correctas: ["-ств(о)"]
- explicacion: "строить → строительство: -ств(о) forma sustantivos de acción o estado."

## sufijos-nominales-005

- tipo: free_text
- orden: 5
- prompt: "Escribí en ruso el sustantivo de agente de «бороться» (luchar)."
- respuestas: ["борец"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "бороться → борец (luchador)."

## sufijos-nominales-006

- tipo: multiple_select
- orden: 6
- prompt: "Seleccioná los sustantivos formados con el sufijo -ист."
- opciones: ["марксист", "футболист", "туризм", "журналист", "строительство"]
- correctas: ["марксист", "футболист", "журналист"]
- pista: "-ист designa partidarios, profesionales o aficionados."
- explicacion: "марксист, футболист y журналист llevan -ист; туризм lleva -изм y строительство lleva -ств(о)."
