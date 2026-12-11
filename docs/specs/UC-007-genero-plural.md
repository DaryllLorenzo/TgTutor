# UC-007: Serie de género y plural

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-007 |
| Topic | ejercicios |
| Status | Implemented |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-06 |
| Related invariants | UC-002 (repetición espaciada), UC-005 (evaluación), UC-006 (XP) |

## 1. Goal and Trigger

**Goal:** El usuario practica el género y el plural de sustantivos rusos con una serie corta, aprende vocabulario (palabra en ruso + significado) y suma XP sin gastar el tope de `/practicar`.
**Trigger:** El usuario envía `/genderandplurals` o toca «🎯 Género y plural» en el menú.
**Actors:** Usuario, Sistema, Neon.

## 2. Preconditions

- Usuario registrado y con `target_language = ru`.
- Existen ejercicios activos con `en_practica = false` y `skill ∈ {genero, plural}`.

## 3. Main Success Scenario

1. El **Sistema** reinicia la sesión en memoria y selecciona un ejercicio de género/plural que el usuario no haya respondido en el día local; prioriza los que nunca vio.
2. El **Sistema** muestra `«palabra» (significado)` y:
   - `multiple_choice` de género: 3 botones (`masculino`, `femenino`, `neutro`).
   - `free_text` de plural: campo de texto y botón **💡 Pista**.
3. El **Usuario** responde.
4. El **Sistema** evalúa, registra `exercise_attempt`, actualiza la tarjeta (UC-002) y suma XP (UC-006) a `genero` o `plural`.
5. El **Sistema** responde ✅/❌, la explicación, el resumen de la sesión (bien/mal) y del día, y ofrece **Siguiente ➡️** / **Terminar ⏹**.
6. En **Siguiente**, vuelve al paso 1. En **Terminar**, cierra la sesión con su resumen.

## 4. Alternative Flows

### 4a. Ya vio todos los ejercicios en el día local

- **Condition:** No queda ningún ejercicio activo de género/plural sin responder hoy.
- **Flow:** El **Sistema** responde «🎉 ¡Wow! Has terminado todos los ejercicios de hoy», muestra el resumen final (bien/mal) y pide regresar mañana.
- **Outcome:** Success — sin nuevos intentos.

### 4b. Pista

- **Condition:** El usuario toca **💡 Pista** en un plural.
- **Flow:** El **Sistema** muestra la regla de formación del plural sin revelar la respuesta completa.
- **Outcome:** Partial — sin registrar intento.

### 4c. Tarea de escritura pendiente

- **Condition:** Hay un `pending_writing` y además un ejercicio de texto libre en curso.
- **Flow:** La respuesta se evalúa como ejercicio; la tarea de escritura sigue pendiente.
- **Outcome:** Success.

## 5. Postconditions

- **Success:** Fila en `exercise_attempts`; card creada/actualizada; XP sumado en `users` y `skill_progress`; eventos `exercise_sent` (`mode = gp`), `exercise_attempted`, `xp_awarded`, `gp_session_ended` / `gp_finished`.
- **Failure:** Sin intento registrado si el ejercicio no corresponde.

## 6. Business Rules

- **BR-01 (pool separado):** `/practicar` sólo selecciona `en_practica = true`; esta serie sólo `en_practica = false`. Para incorporarla a la práctica en el futuro basta cambiar el flag en el `.md`.
- **BR-02 (sin repetición diaria):** un ejercicio respondido en la fecha local no se vuelve a enviar ese día.
- **BR-03 (skills):** los sets usan `skill = genero` y `skill = plural`; ambas se muestran en `/perfil`.
- **BR-04 (XP):** se reutiliza `review_card` (UC-002/UC-006), por lo que el XP depende del estado de la tarjeta y el intento se registra antes de actualizarla.
- **BR-05 (sesión):** los contadores bien/mal de la sesión se persisten en `practice_sessions` (con caché en `context.user_data`), así sobreviven a reinicios y cortes de conexión; el resumen del día se calcula desde BD e incluye práctica + género/plural.
- **BR-06 (Terminar):** cierra la sesión actual; no bloquea el comando ni el resto del día.
- **BR-07 (fin de día):** si no quedan ejercicios, se muestra el resumen final y no se ofrecen más.
- **BR-08 (tope diario):** esta serie no consume `DAILY_LIMIT`; el tope de `/practicar` y el conteo de práctica cuentan sólo `en_practica = true`. `/progreso` y el feedback muestran además el acumulado total del día (práctica + género/plural) con aciertos, errores y puntaje.

## 7. Observable Evidence and Tests

- **Events:** `exercise_sent {exercise_id, type, skill, mode: "gp"}`, `exercise_attempted`, `xp_awarded`, `gp_session_ended`, `gp_finished`.
- **Callbacks:** `menu:genero_plural`, `ans:<exercise_id>:<índice>`, `hint:<exercise_id>`, `gp:next`, `gp:end`.
- **Files:** `docs/ejercicios/genero/basico-001.md`, `docs/ejercicios/plural/basico-001.md` (60 palabras × 2 = 120 ejercicios).
- **Tests:** `scripts/build_exercises.py --check`; verificación de que `/practicar` no incluye `genero`/`plural`; evaluación de opción única y de plural normalizado.

## 8. Out of Scope

- Audio/pronunciación.
- Generación dinámica con IA.
- Inclusión en `/practicar` (posible cambiando `en_practica: true`).
