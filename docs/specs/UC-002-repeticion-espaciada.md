# UC-002: Repetición espaciada, selección y maestría

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-002 |
| Topic | repeticion-espaciada |
| Status | Implementado |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-09 |
| Related invariants | BR-04 de UC-001, UC-005 |

## 1. Goal and Trigger

**Goal:** que el sistema pregunte más lo que cuesta y menos lo que ya se domina, con
variedad suficiente para no repetir el mismo puñado de ejercicios todos los días.

**Trigger:** el usuario responde un ejercicio (UC-005), o el sistema arma el siguiente
ejercicio de `/practicar` o `/genderandplurals`.

**Actors:** Usuario, Sistema, Neon.

Hay **tres decisiones separadas** que conviene no mezclar:

1. **Repaso espaciado:** ¿cuándo vuelve una tarjeta? (intervalo y `ease_factor`).
2. **Maestría:** ¿cuándo deja de aparecer a diario? (`mastered_at`).
3. **Selección:** entre todo lo elegible, ¿qué se muestra ahora? (variedad).

## 2. Preconditions

- Existe un `exercise` (UC-005) asociado a un `skill` y un `user_id`.
- Existe o se crea una `card` con estado inicial `new`.

## 3. Main Success Scenario

1. El **Sistema** recibe la respuesta del usuario y la evalúa (UC-005).
2. El **Sistema** carga la tarjeta `card` del par `(user_id, exercise_id)`.
3. El **Sistema** incrementa los contadores de la tarjeta:
   `seen_count += 1` y, si acertó, `correct_count += 1`.
4. El **Sistema** aplica el algoritmo de intervalo:
   - **Correcto:** `interval_days = max(1, round(interval_days * ease_factor))`
     (si la tarjeta era nueva, `interval_days = 1`) y
     `ease_factor = min(2.8, ease_factor + 0.1)`.
   - **Incorrecto:** `interval_days = 1`, `ease_factor = max(1.3, ease_factor - 0.2)`
     y `state = relearning`.
5. El **Sistema** evalúa la regla de maestría (sección 6). Si se cumple, marca
   `mastered_at` y alarga el intervalo a `MASTERY_INTERVAL_DAYS` (90 días por defecto).
6. El **Sistema** calcula `next_review_at = now + interval_days * 1 day` y persiste
   `repetitions`, `lapses`, `seen_count`, `correct_count`, `mastered_at` y `last_result`.
7. El **Sistema** registra el evento `card_reviewed` y responde con el resultado, la
   explicación y, si quedó dominado, el aviso 🏆.

## 4. Alternative Flows

### 4a. Primera vez (card `new`)

- **Condition:** No existe card previa.
- **Flow:** se crea con `state=new`, `interval_days=0`, `ease_factor=2.5`,
  `seen_count=0`, `correct_count=0`, `mastered_at=NULL`. Tras evaluar correctamente,
  `state=learning`, `interval_days=1`, `next_review_at = mañana`.
- **Outcome:** Success — card creada.

### 4b. Respuesta inválida (no parseable)

- **Condition:** el input no coincide con el formato esperado del tipo de ejercicio.
- **Flow:** se re-prompt al usuario sin actualizar la card ni los contadores.
- **Outcome:** Partial — no hay cambio de estado.

### 4c. Timeout de respuesta

- **Condition:** pasan > 24 h sin responder un ejercicio enviado.
- **Flow:** se marca `lapse` (equivale a incorrecto) en una tarea programada y se
  reprograma a 1 día.
- **Outcome:** Failure registrado como lapse.

### 4d. Tarjeta ya revisada hoy

- **Condition:** se intenta revisar la misma card dos veces en el día local.
- **Flow:** no se toca la card; se devuelve `skipped = already_reviewed_today`.
- **Outcome:** Partial — sin cambio.

### 4e. Ejercicio dominado

- **Condition:** `mastered_at IS NOT NULL`.
- **Flow:** deja de ser candidato del pool diario. Vuelve sólo cuando
  `next_review_at <= now()` como **repaso de mantenimiento** (cada ~90 días).
- **Outcome:** Success — no se muestra a diario, pero no se olvida.

## 5. Selection Strategy (variedad)

`select_exercise(user_id, skill=None, lang)` elige **un** ejercicio por llamada, en
este orden de prioridad:

1. **Vencidas.** Cards con `next_review_at <= now()`, activas, del pool
   (`en_practica = TRUE`), que **no** se respondieron hoy. Se ordenan por
   `next_review_at ASC` y se elige al azar entre las 10 más atrasadas. Incluye el
   repaso de mantenimiento de las dominadas.
2. **Nuevas.** Ejercicios que el usuario nunca vio (sin card), del **nivel más bajo
   disponible**. Se eligen al azar dentro de ese nivel para no introducirlos siempre
   en el mismo orden.
3. **No dominadas y no respondidas hoy.** Se ordenan por `cards.updated_at ASC` (la
   que hace más tiempo no se repasa) y se elige al azar entre las 5 más antiguas.
   Así se evita reciclar justo lo que se acaba de responder.
4. **Fallback.** Si todo está dominado o ya se respondió hoy, se muestra la tarjeta
   más antigua. Nunca se deja al usuario sin ejercicio si hay contenido activo.

Reglas transversales:

- Un ejercicio respondido en la **fecha local** del usuario no se vuelve a mostrar ese
  día (independiente de la regla BR-05 de no revisar dos veces la misma card).
- Las **dominadas no compiten** en los pasos 2 y 3.
- El botón **Siguiente** ya **no fija el skill**: alterna entre skills para que la
  sesión no se convierta en cinco preguntas del mismo tema.
- `/genderandplurals` usa la misma estrategia, pero acotada a los sets con
  `en_practica = FALSE` (skills `genero` y `plural`).

## 6. Business Rules

- **BR-01:** `ease_factor` inicial = 2.5; rango [1.3, 2.8].
- **BR-02:** Correcto → `interval = interval * ease_factor`; Incorrecto → `interval = 1`.
- **BR-03:** `state` ∈ {`new`, `learning`, `review`, `relearning`}.
- **BR-04:** "Qué toca hoy" = cards con `next_review_at <= now()`, ordenadas por
  `next_review_at ASC`, limitadas a 20 por consulta.
- **BR-05:** Una misma card no se revisa dos veces en el mismo día local.
- **BR-06:** Se registra `exercise_attempt` **antes** de actualizar la card
  (consistencia, UC-005 BR-07).
- **BR-07:** La selección prioriza vencidas → nuevas → no dominadas → fallback, y
  excluye lo respondido hoy.
- **BR-08 (maestría):** una card queda dominada cuando se cumplen **todas** estas
  condiciones:
  - `mastery_score = (seen_count + correct_count) / 2 >= MASTERY_MIN_SCORE` (4)
  - `correct_count >= MASTERY_MIN_CORRECT` (4)
  - `correct_count / seen_count >= MASTERY_MIN_ACCURACY` (0.85)
  - `interval_days >= MASTERY_MIN_INTERVAL` (21)
  - `ease_factor >= MASTERY_MIN_EASE` (2.5)

  Al dominarse, `mastered_at = now()` y el intervalo pasa a
  `MASTERY_INTERVAL_DAYS` (90), con tope `MASTERY_MAX_INTERVAL` (365).
- **BR-09:** Un **fallo** limpia `mastered_at` (vuelve al pool normal en
  `relearning`) y reinicia el intervalo a 1 día.
- **BR-10:** Toda respuesta actualiza `seen_count` y `correct_count`, incluso si la
  card ya estaba dominada.
- **BR-11:** El tope diario de `/practicar` es `DAILY_LIMIT` (default **20**,
  configurable por entorno). Al alcanzarlo no se envían más ejercicios ese día.

### Por qué esta fórmula de maestría

La idea original era `(x veces repetida + y veces correcta) / 2 > umbral`. Se
conserva como **`mastery_score`** (visible y documentado), pero por sí sola no basta:

- El promedio simple **cuenta dos veces** el mismo acierto y no distingue 4/4 de 8/4.
- No mira la **precisión**: 6 repeticiones con 3 fallos no debería retirar la tarjeta.
- No mira el **intervalo**: una tarjeta recién creada no es "dominada" aunque tenga
  suerte.

Por eso la regla final combina el score pedido con precisión, intervalo y ease. Con
los defaults, una tarjeta que nunca falló y ya tiene 4–7 aciertos, ease 2.8 e
intervalo ≥ 21 días se retira del día a día. Ejemplo real del historial:

| Ejercicio | Intentos | Aciertos | Score | Ease | Intervalo | ¿Dominado? |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: |
| `casos-acusativo-001` | 7 | 7 | 7.0 | 2.80 | 62 d | Sí |
| `conj-presente-001` | 5 | 5 | 5.0 | 2.80 | 62 d | Sí |
| `orac-estructuras-001` | 5 | 5 | 5.0 | 2.80 | 62 d | Sí |
| `conj-segunda-001` | 4 | 4 | 4.0 | 2.80 | 22 d | Sí |
| `conj-pasado-001` | 5 | 4 | 4.5 | 2.70 | 31 d | No (precisión 80% < 85%) |
| `oraciones-conectores-001` | 3 | 3 | 3.0 | 2.80 | 8 d | No (score 3 < 4) |

## 7. Configuración (sin tocar código)

| Variable | Default | Significado |
| :--- | ---: | :--- |
| `DAILY_LIMIT` | `20` | Tope de preguntas diarias de `/practicar`. |
| `MASTERY_MIN_SCORE` | `4` | Umbral de `(intentos + aciertos) / 2`. |
| `MASTERY_MIN_CORRECT` | `4` | Aciertos mínimos acumulados. |
| `MASTERY_MIN_ACCURACY` | `0.85` | Precisión mínima `aciertos / intentos`. |
| `MASTERY_MIN_INTERVAL` | `21` | Intervalo mínimo en días para dominar. |
| `MASTERY_MIN_EASE` | `2.5` | `ease_factor` mínimo para dominar. |
| `MASTERY_INTERVAL_DAYS` | `90` | Cada cuántos días vuelve una dominada. |
| `MASTERY_MAX_INTERVAL` | `365` | Tope del intervalo de mantenimiento. |

> Cambiar una variable afecta a las **próximas** revisiones. Las tarjetas ya
> dominadas no se recalculan hasta que vuelvan a revisarse. El backfill de
> `schema.sql` usa los valores por defecto.

## 8. Postconditions

- **Success:** fila de `cards` actualizada con `next_review_at` coherente,
  contadores y `mastered_at`; evento `card_reviewed` registrado.
- **Failure:** card sin cambios (4b/4d) o con `lapse` incrementado (4c).

## 9. Observable Evidence and Tests

- **Events:** `card_reviewed {card_id, exercise_id, correct, new_interval,
  ease_factor, state}`.
- **CLI / API:** `review_card(user_id, exercise_id, correct) -> Card`;
  `select_exercise(...)`; sin endpoints públicos.
- **Files:** tabla `cards (…, seen_count, correct_count, mastered_at, …)`.
- **Tests:**
  - `test_new_card_goes_to_learning`
  - `test_correct_increases_interval`
  - `test_wrong_resets_to_one_day`
  - `test_ease_factor_bounds`
  - `test_due_cards_ordered`
  - `test_mastered_card_is_skipped_in_selection`
  - `test_lapse_unmaster_card`
  - `test_mastery_score_rule`
  - `test_selection_prefers_unseen_then_least_recent`

## 10. Out of Scope

- Variante SM-2 completa con `quality` 0–5 (usamos binario correcto/incorrecto).
- FSRS o modelos basados en ML.
- Repaso intra-día (solo granularidad diaria).
- Generación dinámica de ejercicios (el pool es fijo, en `.md`).

## 11. Open Questions

- ¿Aceptamos "casi correcto" (typo) como correcto? Por ahora no: cuenta como
  incorrecto en `free_text`, salvo variantes aceptadas explícitas.
- ¿Queremos un `/repaso` manual para forzar una tarjeta dominada? Hoy vuelve sola por
  mantenimiento; un comando explícito queda como mejora futura.
