# UC-009: Oración con IA

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-009 |
| Topic | ia |
| Status | Implemented |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-18 |
| Related invariants | UC-005 (evaluación), UC-002 (no aplica: no crea tarjetas) |

## 1. Goal and Trigger

**Goal:** El usuario recibe 4 palabras rusas y debe construir una sola oración que las use todas; la IA corrige la gramática, señala si faltó alguna palabra y propone mejores versiones.
**Trigger:** El usuario envía `/oracionia` o toca «🧠 Oración con IA» en el menú.
**Actors:** Usuario, Sistema, OpenRouter (IA).

## 2. Preconditions

- Usuario registrado y con `target_language = ru`.
- `OPEN_ROUTER_API_KEY` configurada. Si falta o la IA falla, el flujo avisa y no rompe el bot.

## 3. Main Success Scenario

1. El **Sistema** pide a la IA un ejercicio: 4 palabras frecuentes del nivel del usuario, su traducción, una consigna y una pista.
2. El **Sistema** guarda la consigna en `users.pending_sentence` y muestra las palabras con su significado.
3. El **Usuario** responde con una oración escrita.
4. El **Sistema** envía la oración y las palabras obligatorias a la IA.
5. La **IA** devuelve `correct`, `score`, `usa_todas`, `feedback`, `corrected` y hasta 4 `sugerencias`.
6. El **Sistema** borra `pending_sentence`, registra el evento y responde con el veredicto, la corrección y las sugerencias.

## 4. Alternative Flows

### 4a. La IA no responde al generar el ejercicio

- **Condition:** OpenRouter falla o devuelve un JSON inválido.
- **Flow:** El **Sistema** responde «⚠️ No se pudo generar el ejercicio con IA ahora» y no guarda nada.
- **Outcome:** Failure — el usuario puede reintentar con `/oracionia`.

### 4b. La IA no responde al corregir

- **Condition:** OpenRouter falla o devuelve un JSON inválido al corregir.
- **Flow:** El **Sistema** avisa que no se pudo corregir y conserva `pending_sentence` para reintentar; el usuario también puede empezar otra con `/oracionia`.
- **Outcome:** Partial — sin veredicto.

### 4c. Faltan palabras obligatorias

- **Condition:** La IA devuelve `usa_todas = false`.
- **Flow:** El **Sistema** añade «⚠️ No usaste todas las palabras obligatorias» al feedback.
- **Outcome:** Success — con observación.

### 4d. Hay un ejercicio o una redacción pendiente

- **Condition:** Coinciden `pending_sentence` con un ejercicio de texto libre o con `pending_writing`.
- **Flow:** El ejercicio en curso tiene prioridad; después `pending_sentence`; por último la redacción. Las tareas no se borran entre sí.
- **Outcome:** Success.

## 5. Postconditions

- **Success:** `pending_sentence = NULL`; eventos `ai_sentence_task_sent {palabras}` y `ai_sentence_graded {correct, score, words}`.
- **Failure:** Sin cambios en `pending_sentence` si la corrección no se pudo completar.

## 6. Business Rules

- **BR-01 (alcance):** la IA se usa sólo para texto libre; este comando no genera ejercicios del pool ni crea tarjetas de repetición espaciada.
- **BR-02 (nivel):** el nivel se deriva de `xp_total` con `level_for` (UC-006).
- **BR-03 (palabras):** el prompt pide 4 palabras; se aceptan hasta 5 y se descartan las vacías.
- **BR-04 (formas):** el usuario puede flexionar las palabras (caso, número, tiempo); la IA decide si la oración cumple.
- **BR-05 (persistencia):** la consigna vive en `users.pending_sentence` para sobrevivir a reinicios de Render.
- **BR-06 (best-effort):** cualquier fallo de la IA devuelve `None` y se informa sin traceback.
- **BR-07 (no XP):** el comando no otorga XP; es práctica libre de producción.

## 7. Observable Evidence and Tests

- **Events:** `ai_sentence_task_sent`, `ai_sentence_graded`.
- **Callbacks:** `menu:oracionia`.
- **Columns:** `users.pending_sentence` (jsonb).
- **Files:** `ai.py` (`suggest_sentence_task`, `grade_sentence`), `bot.py` (`oracionia_command`, `on_text`).
- **Tests:** verificación manual con `/oracionia`; con la clave ausente debe responder el aviso sin excepción.

## 8. Out of Scope

- Audio/pronunciación.
- Guardar el historial de oraciones en una tabla propia.
- XP, rachas o tarjetas para este comando.
