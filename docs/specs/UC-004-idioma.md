# UC-004: Gestionar idioma objetivo (multi-idioma futuro)

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-004 |
| Topic | idioma |
| Status | Draft |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-04 |
| Related invariants | BR-02 de UC-003 |

## 1. Goal and Trigger

**Goal:** El usuario aprende un idioma objetivo (hoy `ru`, mañana también `en`) sin mezclar contenidos, y puede cambiar de idioma sin perder progreso previo.
**Trigger:** El usuario envía `/idioma` o cambia `target_language` desde `/config`.
**Actors:** Usuario, Sistema, Neon.

## 2. Preconditions

- Usuario registrado (UC-003).
- Existe al menos un idioma en la tabla `languages` con `is_active=true`.

## 3. Main Success Scenario

1. El **Usuario** envía `/idioma`.
2. El **Sistema** lista idiomas activos (`ru`, `en`) con un botón por idioma y marca el actual.
3. El **Usuario** selecciona un idioma.
4. El **Sistema** valida que el idioma exista y esté activo, y actualiza `users.target_language`.
5. El **Sistema** confirma y ajusta el filtro de ejercicios (UC-005) y tarjetas (UC-002) a ese `language_code`.
6. El **Sistema** registra `language_changed`.

## 4. Alternative Flows

### 4a. Idioma sin contenido

- **Condition:** `language_code` existe pero no hay `exercises` cargados.
- **Flow:** El **Sistema** informa "Aún no hay contenido para este idioma" y no cambia la preferencia.
- **Outcome:** Failure — sin cambio.

### 4b. Cambio con tarjetas activas del idioma anterior

- **Condition:** El usuario tiene cards en `review` del idioma previo.
- **Flow:** El **Sistema** conserva las cards (no las borra) y solo cambia el filtro activo; las cards quedan "pausadas" hasta volver al idioma.
- **Outcome:** Success — progreso preservado.

## 5. Postconditions

- **Success:** `users.target_language` actualizado; nuevas consultas filtran por ese idioma; `events.language_changed` registrado.
- **Failure:** Sin cambio de preferencia.

## 6. Business Rules

- **BR-01:** Todo `exercise` y `card` lleva `language_code` (`ru` | `en` | ...). (paso 5)
- **BR-02:** `target_language` (idioma a aprender) y `ui_language` (idioma de la interfaz) son campos independientes. (paso 4)
- **BR-03:** Un usuario solo puede tener un `target_language` activo a la vez. (paso 4)
- **BR-04:** Cambiar de idioma no elimina cards ni historial del idioma anterior. (paso 4b)
- **BR-05:** Si `target_language` no tiene contenido, el sistema hace fallback a `ru` solo para el plan diario, pero no cambia la preferencia. (paso 4a)

## 7. Observable Evidence and Tests

- **Events:** `language_changed {user_id, from, to}`.
- **CLI / API:** `/idioma` → botones; callback `lang:<code>`.
- **Files:** tablas `languages (code, name, is_active)` y `exercises.language_code`, `cards.language_code`.
- **Tests:** `test_list_active_languages`, `test_change_language_persists`, `test_cards_preserved_across_language_switch`, `test_no_content_blocks_switch`.

## 8. Out of Scope

- Traducción automática de contenido (fase 2 con IA).
- UI multi-idioma completa (solo `es` en fase 1; `ui_language` queda preparado).

## 9. Open Questions

- ¿Un mismo usuario puede estudiar dos idiomas en paralelo? Fase 1: no. Fase 2: sí, con `target_language` por sesión.
