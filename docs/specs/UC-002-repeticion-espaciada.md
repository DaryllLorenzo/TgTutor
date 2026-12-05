# UC-002: Programar repaso con repetición espaciada

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-002 |
| Topic | repeticion-espaciada |
| Status | Draft |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-04 |
| Related invariants | BR-02 de UC-001 |

## 1. Goal and Trigger

**Goal:** Cada ejercicio respondido actualiza el estado de su tarjeta y calcula la próxima fecha de repaso, de forma que el sistema pregunte más lo fallado y menos lo dominado.
**Trigger:** El usuario envía una respuesta a un ejercicio (UC-005), o el sistema consulta "qué toca hoy" al armar el plan (UC-001).
**Actors:** Usuario, Sistema, Neon.

## 2. Preconditions

- Existe un `exercise` (UC-005) asociado a un `skill` y un `user_id`.
- Existe o se crea una `card` con estado inicial `new`.

## 3. Main Success Scenario

1. El **Sistema** recibe la respuesta del usuario y la evalúa (UC-005).
2. El **Sistema** carga la tarjeta `card` del par `(user_id, exercise_id)`.
3. El **Sistema** aplica el algoritmo: si correcto, multiplica `interval_days` por `ease_factor` y suma +0.1 al `ease_factor` (máx 2.8); si incorrecto, `interval_days = 1`, resta −0.2 al `ease_factor` (mín 1.3) y marca `state = relearning`.
4. El **Sistema** calcula `next_review_at = now + interval_days * 1 day` y lo persiste junto con `repetitions`, `lapses` y `last_result`.
5. El **Sistema** registra el evento `card_reviewed` y responde al usuario con el resultado + explicación.

## 4. Alternative Flows

### 4a. Primera vez (card `new`)

- **Condition:** No existe card previa.
- **Flow:** El **Sistema** crea la card con `state=new`, `interval_days=0`, `ease_factor=2.5`, `repetitions=0`. Tras evaluar, `state=learning`, `interval_days=1`, `next_review_at = mañana`.
- **Outcome:** Success — card creada.

### 4b. Respuesta inválida (no parseable)

- **Condition:** El input del usuario no coincide con el formato esperado del tipo de ejercicio.
- **Flow:** El **Sistema** re-prompt al usuario sin actualizar la card.
- **Outcome:** Partial — no hay cambio de estado.

### 4c. Timeout de respuesta

- **Condition:** Pasan > 24 h sin respuesta a un ejercicio enviado.
- **Flow:** El **Sistema** marca `lapse` (equivale a incorrecto) en una tarea programada diaria y reprograma a 1 día.
- **Outcome:** Failure registrado como lapse.

## 5. Postconditions

- **Success:** Fila de `cards` actualizada con `next_review_at` coherente; `events.card_reviewed` registrado.
- **Failure:** Card sin cambios (4b) o con `lapse` incrementado (4c).

## 6. Business Rules

- **BR-01:** `ease_factor` inicial = 2.5; rango [1.3, 2.8]. (paso 3)
- **BR-02:** Correcto → `interval = interval * ease_factor`; Incorrecto → `interval = 1`. (paso 3)
- **BR-03:** `state` ∈ {`new`, `learning`, `review`, `relearning`}. (paso 3)
- **BR-04:** "Qué toca hoy" = cards con `next_review_at <= now()` ordenadas por `next_review_at ASC`, limitado a 20 por sesión. (paso 2, usado por UC-001)
- **BR-05:** Una misma card no puede revisarse dos veces en el mismo día local. (paso 3)

## 7. Observable Evidence and Tests

- **Events:** `card_reviewed {card_id, user_id, skill, correct, new_interval, next_review_at}`.
- **CLI / API:** función `review_card(card, correct) -> Card`; sin endpoints públicos.
- **Files:** tabla `cards (id, user_id, exercise_id, skill, state, interval_days, ease_factor, repetitions, lapses, next_review_at, last_result)`.
- **Tests:** `test_new_card_goes_to_learning`, `test_correct_increases_interval`, `test_wrong_resets_to_one_day`, `test_ease_factor_bounds`, `test_due_cards_ordered`.

## 8. Out of Scope

- Variante SM-2 completa con `quality` 0–5 (usamos binario correcto/incorrecto).
- FSRS o modelos basados en ML (fase 2).
- Repaso intra-día (solo granularidad diaria).

## 9. Open Questions

- ¿Aceptamos "casi correcto" (typo) como correcto? Por ahora no: cuenta como incorrecto en `free_text`, salvo variantes aceptadas explícitas.
