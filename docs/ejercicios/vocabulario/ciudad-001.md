---
set_id: vocabulario-ciudad-001
titulo: "La ciudad y el transporte"
skill: vocabulario
lang: ru
nivel: 1
tags: [ciudad, transporte, direcciones, a1]
version: 1
activo: true
---

# La ciudad y el transporte

Lugares de la ciudad, transporte y frases para preguntar cómo llegar.

## vocabulario-ciudad-001

- tipo: multiple_choice
- orden: 1
- prompt: "¿Qué significa «магазин»?"
- opciones: ["tienda", "escuela", "hospital", "calle"]
- correctas: ["tienda"]
- explicacion: "магазин = tienda."

## vocabulario-ciudad-002

- tipo: multiple_choice
- orden: 2
- prompt: "¿Cómo se dice «calle»?"
- opciones: ["улица", "площадь", "дом", "город"]
- correctas: ["улица"]
- explicacion: "улица = calle; площадь = plaza; дом = casa; город = ciudad."

## vocabulario-ciudad-003

- tipo: multiple_choice
- orden: 3
- prompt: "¿Qué significa «метро»?"
- opciones: ["metro", "autobús", "tren", "taxi"]
- correctas: ["metro"]
- explicacion: "метро = metro. Es un medio de transporte muy común en las ciudades rusas."

## vocabulario-ciudad-004

- tipo: fill_blank
- orden: 4
- prompt: "Я иду в ___ . (la tienda)"
- respuestas: ["магазин"]
- pista: "«ir a un lugar» = идти в + acusativo. магазин no cambia (inanimado)."
- explicacion: "Я иду в магазин = Voy a la tienda."

## vocabulario-ciudad-005

- tipo: free_text
- orden: 5
- prompt: "Escribí en ruso: «¿Dónde está el hospital?»."
- respuestas: ["где больница", "где находится больница"]
- normalizar: [lower, trim, collapse_spaces, strip_punct, yo_to_e]
- explicacion: "где = dónde. Где больница? / Где находится больница?"
