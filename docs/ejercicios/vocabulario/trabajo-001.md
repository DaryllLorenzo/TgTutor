---
set_id: vocabulario-trabajo-001
titulo: "Profesiones y trabajo"
skill: vocabulario
lang: ru
nivel: 1
tags: [trabajo, profesiones, a1]
material: docs/materiales/Repaso general.txt
version: 1
activo: true
---

# Profesiones y trabajo

Oficios, lugares de trabajo y acciones relacionadas.

## vocabulario-trabajo-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Qué significa «врач»?"
- opciones: ["médico", "profesor", "ingeniero", "abogado"]
- correctas: ["médico"]
- explicacion: "врач = médico."

## vocabulario-trabajo-002

- tipo: fill_blank
- orden: 2
- prompt: "Мой брат — ___ . (profesor)"
- respuestas: ["учитель"]
- pista: "Профессор = profesor; учитель = maestro."
- explicacion: "учитель = maestro/profesor."

## vocabulario-trabajo-003

- tipo: multiple_select
- orden: 3
- prompt: "Seleccioná las profesiones."
- opciones: ["врач", "учитель", "инженер", "завод", "студент"]
- correctas: ["врач", "учитель", "инженер"]
- pista: "«завод» es fábrica; «студент» es estudiante."

## vocabulario-trabajo-004

- tipo: free_text
- orden: 4
- prompt: "Escribí en ruso: «trabajo en una oficina»."
- respuestas: ["я работаю в офисе"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "работать в офисе."

## vocabulario-trabajo-005

- tipo: fill_blank
- orden: 5
- prompt: "Она ___ (работать) в банке."
- respuestas: ["работает"]
- explicacion: "работать → она работает."