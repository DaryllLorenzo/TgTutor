# UC-001: Enviar recordatorio diario de estudio

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-001 |
| Topic | recordatorios |
| Status | Implemented |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-09 |
| Related invariants | N/A |

## 1. Goal and Trigger

**Goal:** El usuario recibe a su hora configurada (default 07:00) un mensaje en Telegram con el plan del día y un ejercicio de calentamiento, sin haber tenido que abrir la app.
**Trigger:** Ejecución programada de **cron-job.org** (cada 15 min, 03:00–06:45 America/Bogota) que hace `GET /cron/reminder` al servicio de Render (también acepta `POST`).
**Actors:** cron-job.org (cron), Sistema (bot Python en Render), Usuario (receptor), Neon (persistencia).

## 2. Preconditions

- Usuario registrado (UC-003) con `timezone` y `reminder_enabled = true`.
- Endpoint `/cron/reminder` desplegado y protegido con `CRON_SECRET` (env var en Render y header del job de cron-job.org).
- `DATABASE_URL` (Neon) accesible desde Render.
- Job `9020452` de cron-job.org habilitado.

## 3. Main Success Scenario

1. **cron-job.org** ejecuta el job a la hora programada y envía `GET /cron/reminder` con `Authorization: Bearer <CRON_SECRET>`.
2. El **Sistema** valida el secreto y consulta en Neon si el usuario ya completó al menos un ejercicio hoy (fecha local del usuario).
3. El **Sistema** arma el plan del día (5 bloques de 5 min: conjugaciones, casos, verbos, vocabulario, oraciones) y selecciona 1 ejercicio de calentamiento vía UC-002.
4. El **Sistema** envía el mensaje a Telegram con el plan y el ejercicio, y registra el evento `reminder_sent` en `events`.
5. **cron-job.org** recibe `200 OK` y cierra la ejecución como exitosa.

## 4. Alternative Flows

### 4a. Usuario ya estudió hoy

- **Condition:** Existe al menos un `exercise_attempt` del usuario con fecha local = hoy.
- **Flow:** El **Sistema** responde `200 {"ok":true,"skipped":"already_studied"}` y envía un mensaje breve de refuerzo ("Ya cumpliste hoy 🔥 racha: N días") sin plan.
- **Outcome:** Partial — no se envía plan, sí un mensaje motivacional.

### 4b. Secreto inválido o ausente

- **Condition:** Falta header o `CRON_SECRET` no coincide.
- **Flow:** El **Sistema** responde `401` y registra `cron_rejected` con la IP.
- **Outcome:** Failure — no se envía nada al usuario.

### 4c. Cold start de Render (bot dormido)

- **Condition:** El servicio gratuito estaba suspendido y la primera petición tarda ~20–60 s.
- **Flow:** Render **retiene el `GET`** en el edge y lo ejecuta cuando la instancia está lista; el `requestTimeout` del job es 120 s. Un `POST` en cambio se corta en ~1 s y no despierta la instancia, por eso el cron usa `GET`.
- **Outcome:** Success si el `GET` completa dentro de los 120 s; Failure si el job queda deshabilitado o el servicio no responde (ver 4d).

### 4d. Job de cron-job.org deshabilitado

- **Condition:** El job `9020452` está `disabled` o cron-job.org lo deshabilita tras fallos.
- **Flow:** Ninguna petición llega al bot; el usuario no recibe recordatorio.
- **Outcome:** Failure — el sistema no detecta el fallo por sí solo (ver Open Questions).

## 5. Postconditions

- **Success:** `events` contiene un `reminder_sent` con `user_id`, `plan_id`, `timestamp`; el usuario recibió el mensaje en Telegram.
- **Failure:** `events` contiene `cron_failed` o `cron_rejected`; el usuario no recibió mensaje.

## 6. Business Rules

- **BR-01:** La hora del recordatorio es configurable por usuario (`users.reminder_time`, default `07:00`) en su `timezone`. (paso 1)
- **BR-02:** No se envía plan si el usuario ya completó al menos un ejercicio hoy en su fecha local. (paso 2 / 4a)
- **BR-03:** `/cron/reminder` exige `CRON_SECRET` en `Authorization: Bearer`. (paso 2 / 4b)
- **BR-04:** El cron usa `GET` con `requestTimeout` de 120 s para absorber el cold start. (paso 4c)
- **BR-05:** El mensaje del plan debe incluir 5 bloques y un enlace/botón "Comenzar" al primer ejercicio. (paso 4)

## 7. Observable Evidence and Tests

- **Events:** `reminder_sent {user_id, plan_id, sent_at, timezone}`, `reminder_skipped {user_id, reason}`, `cron_rejected {ip, reason}`, `cron_failed {attempt, error}`.
- **CLI / API:** `GET /cron/reminder` (o `POST`) → `200 {"ok":true,"sent":1}` o `200 {"ok":true,"skipped":"already_studied"}`; `401` si secreto inválido; `5xx` si Neon caído.
- **Files:** job `9020452` de cron-job.org; historial de ejecuciones accesible en cron-job.org.
- **Tests:** `test_reminder_sent_when_not_studied`, `test_reminder_skipped_when_studied`, `test_cron_rejects_bad_secret`, `test_cron_get_and_post`.

## 8. Out of Scope

- Notificaciones push nativas fuera de Telegram.
- Múltiples recordatorios por día (fase 2).
- Recordatorios adaptativos por comportamiento (fase 2, requiere IA).

## 9. Open Questions

- ¿Cómo detectar que el job quedó deshabilitado? Propuesta: activar las notificaciones de fallo de cron-job.org y/o un heartbeat semanal que alerte si no hubo `reminder_sent` en 2 días.
- ¿Reenviar el plan si el usuario no interactúa en X horas? Pendiente de definir.

## 10. Notas de implementación (Fase 1)

- `GET /cron/reminder` (o `POST`) ya envía el mensaje real: consulta los usuarios con `reminder_enabled`, arma el plan de 5 bloques y un calentamiento vía UC-002/UC-005, envía por Telegram y registra `reminder_sent` o `reminder_skipped`.
- En modo polling el envío usa una instancia de `Bot` por ejecución (no depende del loop de la app principal).
- La respuesta al cron devuelve `{"ok": true, "sent": N, "skipped": N, "failed": N, "writing": N}`.
- Los **sábados** (fecha local del usuario) el mismo cron envía además la tarea de escritura semanal (una por semana; `writing_submitted_this_week` evita repetir) y la registra como `writing_assigned`. La tarea queda en `users.pending_writing` para que el bot la lea al recibir el texto, aunque el envío venga del proceso de cron.
