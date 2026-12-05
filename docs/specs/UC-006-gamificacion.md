# UC-006: Mostrar perfil y gamificación (rachas, XP, niveles)

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-006 |
| Topic | gamificacion |
| Status | Implemented |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-04 |
| Related invariants | BR-05 de UC-002 |

## 1. Goal and Trigger

**Goal:** El usuario ve su perfil con días practicados, racha actual y máxima, XP total, nivel global y nivel por `skill`; cada respuesta correcta otorga XP y puede subir de nivel.
**Trigger:** El usuario envía `/perfil` (o pulsa "Mi perfil"), o termina una sesión de práctica (resumen de sesión).
**Actors:** Usuario, Sistema, Neon.

## 2. Preconditions

- Usuario registrado (UC-003).
- Existen eventos `exercise_attempted` y cards (UC-002, UC-005).

## 3. Main Success Scenario

1. El **Usuario** envía `/perfil`.
2. El **Sistema** agrega desde `exercise_attempts` y `cards`: `days_practiced` (días únicos con ≥1 intento), `current_streak`, `longest_streak`, `xp_total`.
3. El **Sistema** calcula `level_global = level_for(xp_total)` y `level_per_skill` para cada `skill` con la misma fórmula.
4. El **Sistema** envía una tarjeta con: racha 🔥, días totales, nivel global + barra de progreso, y una fila por skill (nivel + puntos).
5. El **Sistema** registra `profile_viewed`.

## 4. Alternative Flows

### 4a. Usuario sin historial

- **Condition:** `exercise_attempts` vacío para el usuario.
- **Flow:** El **Sistema** muestra perfil en cero con CTA "Haz tu primer ejercicio".
- **Outcome:** Success — perfil vacío visible.

### 4b. Primer ejercicio del día (actualización de racha)

- **Condition:** Llega el primer `exercise_attempted` del día local del usuario.
- **Flow:** El **Sistema** verifica si ayer hubo intento: si sí, `current_streak += 1`; si no, `current_streak = 1`. Actualiza `longest_streak = max(longest_streak, current_streak)`. Persiste.
- **Outcome:** Success — racha actualizada.

### 4c. Día perdido (cron diario)

- **Condition:** Pasa un día local sin `exercise_attempted`.
- **Flow:** Una tarea programada diaria resetea `current_streak = 0` para usuarios inactivos ayer.
- **Outcome:** Failure — racha rota (visible en el perfil).

### 4d. Intento duplicado del mismo ejercicio en la misma sesión

- **Condition:** Mismo `(user_id, exercise_id)` respondido dos veces en < 1 h.
- **Flow:** El **Sistema** registra el intento pero **no otorga XP** la segunda vez.
- **Outcome:** Partial — sin XP extra.

## 5. Postconditions

- **Success:** Mensaje de perfil enviado; `events.profile_viewed` registrado; si hubo intento, `users.current_streak` y `xp_total` actualizados.
- **Failure:** Sin cambios de racha (4c).

## 6. Business Rules

- **BR-01 (XP):** `+10` por correcto en `review`, `+5` por correcto en `learning`, `+2` por correcto en `new`; `0` por incorrecto. (paso 2 / 4b)
- **BR-02 (Nivel):** `level_for(xp) = floor((sqrt(1 + 8*xp/100) - 1) / 2) + 1`; equivalente a tabla triangular: N1=0, N2=100, N3=300, N4=600, N5=1000, … (paso 3)
- **BR-03 (Racha):** Un día cuenta como practicado si hay ≥1 `exercise_attempt` en la fecha local del usuario. Se rompe si un día local completo pasa sin intentos. (paso 4b / 4c)
- **BR-04 (Skills con nivel):** `conjugacion`, `casos`, `verbos`, `vocabulario`, `oraciones`; cada uno acumula XP independiente y muestra su propio nivel. (paso 3)
- **BR-05 (Anti-farming):** No se otorga XP dos veces por el mismo `(user_id, exercise_id)` en la misma sesión. (paso 4d)
- **BR-06:** `days_practiced` = `COUNT(DISTINCT date_local)` sobre `exercise_attempts`. (paso 2)

## 7. Observable Evidence and Tests

- **Events:** `xp_awarded {user_id, skill, amount, reason}`, `level_up {user_id, skill, from, to}`, `streak_updated {user_id, current, longest}`, `profile_viewed`.
- **CLI / API:** `/perfil` → mensaje con estadísticas; callback `profile:refresh`.
- **Files:** `users (xp_total, current_streak, longest_streak, days_practiced)`, `skill_progress (user_id, skill, xp, level)`.
- **Tests:** `test_level_thresholds_match_formula`, `test_xp_awarded_per_state`, `test_streak_increments_consecutive_days`, `test_streak_resets_after_gap`, `test_no_double_xp_same_session`, `test_profile_zero_state`.

## 8. Out of Scope

- Logros/insignias (fase 2).
- Ranking entre usuarios (fase 2, requiere multi-usuario).
- Notificaciones de "subiste de nivel" fuera del mensaje de feedback (fase 2).

## 9. Open Questions

- ¿Mostrar XP restante para el siguiente nivel en la tarjeta o solo el nivel? Recomendado: nivel + barra de progreso + "faltan X XP".
- ¿La racha cuenta el día si el usuario solo abrió el bot sin responder? Fase 1: no, requiere ≥1 intento.

## 10. Notas de implementación (Fase 1)

- Cada respuesta guarda `exercise_attempts.skill` (denormalizado desde `exercises`) para consultar históricos por clasificación sin join.
- El feedback incluye la `skill` del ejercicio y el desglose del día; `/perfil` muestra XP, nivel global, nivel por skill, rachas y días practicados.
- Los textos de `/escribir` se guardan en `writing_submissions` y cuentan en el perfil; son la base para estadísticas de escritura a lo largo del tiempo.
- **4c implementado:** `reset_streak_if_inactive()` se ejecuta al inicio del cron diario y pone `current_streak = 0` a quien no tuvo intentos ayer ni hoy (fecha local).
- Se emiten los eventos `xp_awarded`, `level_up` y `profile_viewed`; el feedback avisa "⬆️ ¡Subiste a nivel N!" y `/perfil` muestra barra de progreso con los XP que faltan para el siguiente nivel y estadísticas de escritura (total, promedio, máximo y últimas longitudes).
