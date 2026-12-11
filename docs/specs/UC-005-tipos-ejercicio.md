# UC-005: Presentar y evaluar ejercicios

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-005 |
| Topic | ejercicios |
| Status | Draft |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-04 |
| Related invariants | BR-04 de UC-002 |

## 1. Goal and Trigger

**Goal:** El usuario recibe un ejercicio corto de uno de 4 tipos, lo responde y recibe feedback inmediato; el sistema registra el intento y actualiza la tarjeta.
**Trigger:** El usuario pulsa "Comenzar" en el plan (UC-001) o envía `/practicar`.
**Actors:** Usuario, Sistema, Neon.

## 2. Preconditions

- Usuario registrado y con `target_language` con contenido (UC-004).
- Existe al menos un `exercise` para el `skill` seleccionado.

## 3. Main Success Scenario

1. El **Sistema** selecciona el siguiente ejercicio según UC-002 (due cards primero) y su `type` ∈ {`fill_blank`, `multiple_choice`, `multiple_select`, `free_text`}.
2. El **Sistema** envía el `prompt` con el formato correspondiente al tipo (texto con hueco, 4 botones, N botones, o campo libre).
3. El **Usuario** envía su respuesta (texto o callback).
4. El **Sistema** evalúa según el tipo (ver BR) y determina `correct: bool`.
5. El **Sistema** registra `exercise_attempt` y dispara UC-002 con el resultado.
6. El **Sistema** responde con ✅/❌, la respuesta correcta y una explicación breve, y ofrece "Siguiente".

## 4. Alternative Flows

### 4a. Respuesta no parseable

- **Condition:** El input no encaja con el tipo (p. ej. texto cuando se esperaba callback, o número fuera de rango).
- **Flow:** El **Sistema** pide de nuevo "Elige una de las opciones" sin registrar intento.
- **Outcome:** Partial — sin cambio de card.

### 4b. `multiple_select` sin selección

- **Condition:** El usuario envía "Listo" sin marcar ninguna opción.
- **Flow:** El **Sistema** re-prompt.
- **Outcome:** Partial — sin cambio.

### 4c. `free_text` con variante aceptada

- **Condition:** La respuesta normalizada (trim, minúsculas, sin tildes) coincide con `accepted_variants`.
- **Flow:** El **Sistema** marca `correct=true` aunque no sea idéntica al `correct_answer`.
- **Outcome:** Success.

## 5. Postconditions

- **Success:** Fila en `exercise_attempts` con `is_correct`, `raw_answer`, `normalized_answer`; card actualizada por UC-002.
- **Failure:** Sin `exercise_attempt` registrado (4a/4b).

## 6. Business Rules

- **BR-01 (fill_blank):** `correct_answer` es texto; se compara contra `accepted_variants` normalizadas. (paso 4)
- **BR-02 (multiple_choice):** Exactamente 4 opciones, 1 correcta; el usuario toca un botón. (paso 2)
- **BR-03 (multiple_select):** ≥2 correctas entre las opciones; acierto solo si el conjunto seleccionado == conjunto correcto. (paso 4)
- **BR-04 (free_text):** Comparación normalizada (trim, lowercase, sin tildes, sin puntuación final); sin IA en fase 1. (paso 4)
- **BR-05:** Cada `exercise` tiene `id, language_code, skill, type, prompt, correct_answer(s), accepted_variants, explanation, difficulty, is_active`. (paso 1)
- **BR-06:** `skill` ∈ {`conjugacion`, `casos`, `verbos`, `vocabulario`, `oraciones`}. (paso 1)
- **BR-07:** Se registra `exercise_attempt` **antes** de actualizar la card (consistencia). (paso 5)

## 7. Observable Evidence and Tests

- **Events:** `exercise_sent {exercise_id, type, skill}`, `exercise_attempted {exercise_id, correct, ms}`.
- **CLI / API:** callbacks `ans:<exercise_id>:<índice>` y `done:<exercise_id>` (`multiple_select`); texto libre como mensaje normal.
- **Files:** tablas `exercises`, `exercise_attempts (id, user_id, exercise_id, raw_answer, normalized_answer, is_correct, answered_at)`.
- **Tests:** `test_mc_exactly_four_options`, `test_ms_requires_full_match`, `test_fill_blank_accepts_variants`, `test_free_text_normalization`, `test_attempt_before_card_update`.

## 8. Out of Scope

- Corrección con IA de `free_text` (fase 2).
- Ejercicios de audio/pronunciación.
- Ejercicios generados dinámicamente (fase 2).

## 9. Open Questions

- ¿Timeout de respuesta en segundos? Fase 1: sin timeout por ejercicio; el lapse se marca a las 24 h (UC-002 4c).

## 10. Notas de implementación (Fase 1)

- El índice del callback se resuelve contra el `payload` que se envió al usuario; reordenar `opciones` en el `.md` no rompe nada. Las opciones se guardan siempre por texto en `exercises.payload`.
- El ejercicio en curso (y la selección parcial de `multiple_select`) se persiste en `practice_sessions`, con una caché en `context.user_data`: un reinicio o corte de conexión no hace perder qué se estaba respondiendo. Al retomarlo, el feedback recuerda el prompt del ejercicio.
- Se registran los eventos `exercise_sent` y `exercise_attempted`, además del `exercise_attempt` en BD, antes de llamar a UC-002.
- La `pista` del frontmatter **no** se muestra en el ejercicio: se pide con el botón `hint:<id>` (callback). El campo sigue siendo opcional y se guarda en `payload`.
- Un ejercicio ya respondido en la fecha local del usuario no se vuelve a seleccionar ese día (además de la regla BR-05 de UC-002).
- Cada respuesta muestra el progreso de la práctica (total sobre `DAILY_LIMIT`, default 20) y el acumulado real del día: respuestas, aciertos, errores y puntaje (`aciertos/total`). El acumulado incluye `/practicar` y `/genderandplurals`; también está disponible con `/progreso`.
- El botón **Siguiente** no fija el `skill`: la selección alterna skills para dar variedad. La prioridad completa (vencidas → nuevas → no dominadas) y la regla de maestría están en UC-002 §5–6.
- Una tarjeta dominada (`mastered_at`) se retira del pool diario y sólo vuelve como repaso de mantenimiento; un fallo la devuelve al pool normal.
