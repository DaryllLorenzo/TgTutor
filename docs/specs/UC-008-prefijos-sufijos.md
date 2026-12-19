# UC-008: Serie de prefijos y sufijos

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-008 |
| Topic | ejercicios |
| Status | Implemented |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-18 |
| Related invariants | UC-002 (repetición espaciada), UC-005 (evaluación), UC-006 (XP), UC-007 (serie con comando propio) |

## 1. Goal and Trigger

**Goal:** El usuario practica la formación de palabras rusas con prefijos y sufijos en una serie corta, reconoce el significado o la función de cada afijo y suma XP sin gastar el tope de `/practicar`.
**Trigger:** El usuario envía `/prefijosysufijos` (o el alias `/sufijos`) o toca «🧩 Prefijos y sufijos» en el menú.
**Actors:** Usuario, Sistema, Neon.

## 2. Preconditions

- Usuario registrado y con `target_language = ru`.
- Existen ejercicios activos con `en_practica = false` y `skill ∈ {prefijos, sufijos}`.

## 3. Main Success Scenario

1. El **Sistema** reinicia los contadores de la serie y selecciona un ejercicio de prefijos o sufijos que el usuario no haya respondido en el día local; prioriza los que nunca vio.
2. El **Sistema** muestra el ejercicio según su tipo (`multiple_choice`, `multiple_select`, `fill_blank` o `free_text`).
3. El **Usuario** responde.
4. El **Sistema** evalúa, registra `exercise_attempt`, actualiza la tarjeta (UC-002) y suma XP (UC-006) a `prefijos` o `sufijos`.
5. El **Sistema** responde ✅/❌, la explicación, el resumen de la serie (bien/mal) y del día, y ofrece **Siguiente ➡️** / **Terminar ⏹**.
6. En **Siguiente**, vuelve al paso 1. En **Terminar**, cierra la serie con su resumen.

## 4. Alternative Flows

### 4a. Ya vio todos los ejercicios en el día local

- **Condition:** No queda ningún ejercicio activo de prefijos/sufijos sin responder hoy.
- **Flow:** El **Sistema** responde «🎉 ¡Wow! Has terminado todos los ejercicios de hoy», muestra el resumen final y pide regresar mañana.
- **Outcome:** Success — sin nuevos intentos.

### 4b. Pista

- **Condition:** El usuario toca **💡 Pista**.
- **Flow:** El **Sistema** muestra la regla del prefijo o sufijo sin revelar la respuesta completa.
- **Outcome:** Partial — sin registrar intento.

### 4c. Cambio de serie

- **Condition:** El usuario estaba en `/genderandplurals` y arranca `/prefijosysufijos` (o al revés).
- **Flow:** El **Sistema** reinicia los contadores de la serie activa antes de enviar el primer ejercicio.
- **Outcome:** Success — las series no mezclan sus resúmenes.

### 4d. Tarea de escritura u oración pendiente

- **Condition:** Hay un `pending_writing` o `pending_sentence` y además un ejercicio de texto libre en curso.
- **Flow:** La respuesta se evalúa como ejercicio; la otra tarea sigue pendiente.
- **Outcome:** Success.

## 5. Postconditions

- **Success:** Fila en `exercise_attempts`; card creada/actualizada; XP sumado en `users` y `skill_progress`; eventos `exercise_sent` (`mode = prefijosysufijos`), `exercise_attempted`, `xp_awarded`, `prefijosysufijos_session_ended` / `prefijosysufijos_finished`.
- **Failure:** Sin intento registrado si el ejercicio no corresponde.

## 6. Business Rules

- **BR-01 (pool separado):** `/practicar` sólo selecciona `en_practica = true`; esta serie sólo `en_practica = false` y `skill ∈ {prefijos, sufijos}`.
- **BR-02 (sin repetición diaria):** un ejercicio respondido en la fecha local no se vuelve a enviar ese día.
- **BR-03 (skills):** los sets usan `skill = prefijos` y `skill = sufijos`; ambas aparecen en `/perfil`.
- **BR-04 (XP):** se reutiliza `review_card` (UC-002/UC-006), por lo que el XP depende del estado de la tarjeta y el intento se registra antes de actualizarla.
- **BR-05 (sesión):** los contadores bien/mal se persisten en `practice_sessions` (con caché en `context.user_data`); se comparten con `/genderandplurals` porque sólo hay una serie activa por usuario y se reinician al cambiar de serie.
- **BR-06 (Terminar):** cierra la serie actual; no bloquea el comando ni el resto del día.
- **BR-07 (fin de día):** si no quedan ejercicios, se muestra el resumen final y no se ofrecen más.
- **BR-08 (tope diario):** esta serie no consume `DAILY_LIMIT`.
- **BR-09 (alias):** `/sufijos` se mantiene como alias del comando para no romper conversaciones o costumbres anteriores.

## 7. Observable Evidence and Tests

- **Events:** `exercise_sent {exercise_id, type, skill, mode: "prefijosysufijos"}`, `exercise_attempted`, `xp_awarded`, `prefijosysufijos_session_ended`, `prefijosysufijos_finished`.
- **Callbacks:** `menu:prefijosysufijos`, `ans:<exercise_id>:<índice>`, `done:<exercise_id>`, `hint:<exercise_id>`, `prefijosysufijos:next`, `prefijosysufijos:end`.
- **Files:** `docs/ejercicios/prefijos/*.md` (30 ejercicios) y `docs/ejercicios/sufijos/*.md` (36 ejercicios); materiales en `docs/materiales/Prefijos.txt` y `docs/materiales/Sufijos.txt`.
- **Tests:** `uv run python scripts/build_exercises.py --check`; verificación de que `/practicar` no incluye `prefijos` ni `sufijos`; evaluación de opción única, selección múltiple y respuesta escrita normalizada.

## 8. Out of Scope

- Audio/pronunciación.
- Generación dinámica de ejercicios con IA.
- Inclusión en `/practicar` (posible cambiando `en_practica: true`).
