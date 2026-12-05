# UC-003: Registrar y gestionar usuarios

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-003 |
| Topic | usuarios |
| Status | Draft |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-04 |
| Related invariants | N/A |

## 1. Goal and Trigger

**Goal:** El sistema conoce al usuario, su idioma objetivo, su zona horaria y sus preferencias, y puede cargar su perfil en cualquier mensaje posterior.
**Trigger:** Primer `/start` del usuario, o cualquier actualización de Telegram recibida por el bot.
**Actors:** Usuario (Telegram), Sistema, Neon.

## 2. Preconditions

- El bot está desplegado y recibe updates vía webhook (Render).
- Tabla `users` existe en Neon.

## 3. Main Success Scenario

1. El **Usuario** envía `/start` al bot.
2. El **Sistema** busca en `users` por `telegram_id`.
3. El **Sistema** no encuentra coincidencia y crea la fila con defaults: `target_language='ru'`, `ui_language='es'`, `timezone='UTC'`, `reminder_enabled=true`, `reminder_time='07:00'`.
4. El **Sistema** responde con bienvenida, pide confirmar zona horaria e idioma objetivo y muestra el menú principal.
5. El **Sistema** registra el evento `user_created`.

## 4. Alternative Flows

### 4a. Usuario ya existe

- **Condition:** `telegram_id` ya está en `users`.
- **Flow:** El **Sistema** carga el perfil, actualiza `last_seen_at` y envía el menú principal sin crear fila.
- **Outcome:** Success — sin cambios de configuración.

### 4b. Usuario cambia ajustes

- **Condition:** El usuario envía `/config` y modifica timezone, recordatorio o idioma.
- **Flow:** El **Sistema** valida el input, actualiza la fila y confirma.
- **Outcome:** Success — settings actualizados.

### 4c. `telegram_id` duplicado (race condition)

- **Condition:** Llegan dos `/start` simultáneos.
- **Flow:** El **Sistema** usa `INSERT ... ON CONFLICT (telegram_id) DO NOTHING` y recarga.
- **Outcome:** Partial — una sola fila creada.

## 5. Postconditions

- **Success:** Fila `users` única por `telegram_id`, con defaults válidos; `events.user_created` registrado.
- **Failure:** Sin fila creada o sin cambios (4c).

## 6. Business Rules

- **BR-01:** `telegram_id` es único e inmutable. (paso 2)
- **BR-02:** Defaults: `target_language='ru'`, `ui_language='es'`, `timezone='UTC'`, `reminder_time='07:00'`. (paso 3)
- **BR-03:** El sistema nunca elimina filas de `users` automáticamente; solo marca `deleted_at` si el usuario lo pide. (paso 3)
- **BR-04:** El bot solo acepta `private chats` en fase 1 (no grupos). (paso 1)

## 7. Observable Evidence and Tests

- **Events:** `user_created {user_id, telegram_id}`, `user_updated {user_id, fields}`.
- **CLI / API:** `/start` → mensaje de bienvenida con menú; `/config` → ajustes por argumentos (`tz`, `hora`, `recordatorio`, `idioma`).
- **Files:** tabla `users (id, telegram_id, username, first_name, target_language, ui_language, timezone, reminder_enabled, reminder_time, created_at, last_seen_at, deleted_at)`.
- **Tests:** `test_start_creates_user_once`, `test_start_existing_user_updates_last_seen`, `test_config_persists_timezone`, `test_duplicate_start_is_idempotent`.

## 8. Out of Scope

- Roles/permisos multi-usuario (fase 2 si abres la plataforma).
- Login web o fuera de Telegram.
- Borrado GDPR completo (solo `deleted_at` en fase 1).

## 9. Open Questions

- ¿Permitir más de un usuario en fase 1? El modelo lo soporta, pero el bot puede filtrar por `ADMIN_TELEGRAM_ID` para uso personal. Recomendado: sí filtrar en fase 1.

## 10. Notas de implementación (Fase 1)

- `/config` usa argumentos de texto en vez de un menú de botones; la lista de opciones se muestra con `/config` sin argumentos.
- `ensure_user` se ejecuta en cada interacción para refrescar `last_seen_at`; el alta es `INSERT ... ON CONFLICT DO NOTHING`.
- Fase 1 acepta sólo chats privados (BR-04); los updates de grupos se ignoran.
