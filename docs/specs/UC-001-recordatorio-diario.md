# UC-001: Enviar recordatorio diario de estudio

## Metadata

| Field | Value |
| :--- | :--- |
| ID | UC-001 |
| Topic | recordatorios |
| Status | Implemented |
| Owner | Tú (proyecto personal) |
| Last updated | 2026-12-12 |
| Related invariants | N/A |

## 1. Goal and Trigger

**Goal:** El usuario recibe a su hora configurada (default 07:00) un mensaje en Telegram con el plan del día y un ejercicio de calentamiento, sin haber tenido que abrir la app.
**Trigger:** Ejecución programada de **GitHub Actions** (cada 15 min, 04:00–07:45 America/Bogota = 09–12 UTC) que corre `scripts/remind.py` → `send_daily_reminders()` en el runner (Neon + Telegram directos). El código valida la ventana local por usuario ([reminder_time, +4 h)) antes de enviar: el schedule de GitHub es best-effort y puede llegar dropeado/retrasado horas (2026-12-12: run a las 23:54 UTC → recordatorio 18:54 Bogotá sin este gate). El endpoint `/cron/reminder` y el `workflow_dispatch` quedan para disparos manuales con force.
**Actors:** GitHub Action (cron), Sistema (reminder en el runner; bot Python en Render para el disparo manual), Usuario (receptor), Neon (persistencia).

## 2. Preconditions

- Usuario registrado (UC-003) con `timezone` y `reminder_enabled = true`.
- Secrets `DATABASE_URL` y `TELEGRAM_BOT_TOKEN` cargados en GitHub (para el disparo programado); endpoint `/cron/reminder` protegido con `CRON_SECRET` (para el manual).
- `DATABASE_URL` (Neon) accesible.
- Workflow `.github/workflows/reminder-cron.yml` con `schedule` activo en el repositorio.

## 3. Main Success Scenario

1. **GitHub Actions** ejecuta el workflow a la hora programada y corre `scripts/remind.py`, que llama a `send_daily_reminders()` con `DATABASE_URL` y `TELEGRAM_BOT_TOKEN` de los secrets. (Disparo manual equivalente: `GET /cron/reminder` con `Authorization: Bearer <CRON_SECRET>`.)
2. El **Sistema** valida (en el manual) el secreto y consulta en Neon si el usuario ya completó al menos un ejercicio hoy (fecha local del usuario).
3. El **Sistema** arma el plan del día (5 bloques de 5 min: conjugaciones, casos, verbos, vocabulario, oraciones) y selecciona 1 ejercicio de calentamiento vía UC-002.
4. El **Sistema** envía el mensaje a Telegram con el plan y el ejercicio, y registra el evento `reminder_sent` en `events`.
5. El **GitHub Action** imprime el resumen y termina el run (en rojo si `failed > 0`); en el manual, `cron-job.org`/el cliente recibe `200 OK`.

## 4. Alternative Flows

### 4a. Usuario ya estudió hoy

- **Condition:** Existe al menos un `exercise_attempt` del usuario con fecha local = hoy.
- **Flow:** El **Sistema** responde `200 {"ok":true,"skipped":"already_studied"}` (manual) y envía un mensaje breve de refuerzo ("Ya cumpliste hoy 🔥 racha: N días") sin plan.
- **Outcome:** Partial — no se envía plan, sí un mensaje motivacional.

### 4b. Secreto inválido o ausente (solo disparo manual por endpoint)

- **Condition:** Falta header o `CRON_SECRET` no coincide.
- **Flow:** El **Sistema** responde `401` y registra `cron_rejected` con la IP.
- **Outcome:** Failure — no se envía nada al usuario.

### 4c. Cold start de Render (solo disparo manual por endpoint)

- **Condition:** El servicio gratuito estaba suspendido y la primera petición tarda ~20–60 s.
- **Flow:** El disparo **programado no pasa por Render** (corre en el runner), así que no depende del cold start. Solo el disparo manual vía `/cron/reminder` (o el workflow `reminder.yml`) paga el arranque: Render retiene el `GET` y lo ejecuta cuando la instancia está lista. Por eso el endpoint manual usa `GET`.
- **Outcome:** Success si el `GET` manual completa; el camino programado no se ve afectado.

### 4d. Schedule de GitHub Actions deshabilitado

- **Condition:** El `schedule` del workflow está desactivado, o GitHub lo pausa tras 60 días sin actividad en el repo.
- **Flow:** Ninguna ejecución llega al envío; el usuario no recibe recordatorio.
- **Outcome:** Failure — el sistema no detecta el fallo por sí solo (ver Open Questions).

## 5. Postconditions

- **Success:** `events` contiene un `reminder_sent` con `user_id`, `plan_id`, `timestamp`; el usuario recibió el mensaje en Telegram.
- **Failure:** `events` contiene `cron_failed` o `cron_rejected`; el usuario no recibió mensaje.

## 6. Business Rules

- **BR-01:** La hora del recordatorio es configurable por usuario (`users.reminder_time`, default `07:00`) en su `timezone`. Es el inicio de la ventana de envío `[reminder_time, reminder_time+4h)` validada en el código (ej.: `04:00` → ventana 04:00–08:00); fuera de ventana no se envía nada salvo disparo manual con force. (paso 1)
- **BR-02:** No se envía plan si el usuario ya completó al menos un ejercicio hoy en su fecha local. (paso 2 / 4a)
- **BR-03:** `/cron/reminder` exige `CRON_SECRET` en `Authorization: Bearer`. (paso 2 / 4b)
- **BR-04:** El disparo programado corre en el runner de GitHub Actions (`scripts/remind.py`); no depende de despertar Render. El endpoint manual acepta `GET` y `POST`. (paso 1 / 4c)
- **BR-05:** El mensaje del plan debe incluir 5 bloques y un enlace/botón "Comenzar" al primer ejercicio. (paso 4)

## 7. Observable Evidence and Tests

- **Events:** `reminder_sent {user_id, plan_id, sent_at, timezone}`, `reminder_skipped {user_id, reason}`, `cron_rejected {ip, reason}`, `cron_failed {attempt, error}`.
- **CLI / API:** workflow programado `reminder-cron.yml` → imprime `{"sent": N, "skipped": N, "failed": N, "writing": N, "outside_window": N}` (exit 1 si `failed > 0`; `outside_window` cuenta usuarios salteados por llegar el run fuera de su ventana local); endpoint manual `GET /cron/reminder` (o `POST`) → `200 {"ok":true,...}` con force; `401` si secreto inválido; `5xx` si Neon caído.
- **Files:** `.github/workflows/reminder-cron.yml` y `scripts/remind.py` versionados; log del run accesible en GitHub Actions.
- **Tests:** `test_reminder_sent_when_not_studied`, `test_reminder_skipped_when_studied`, `test_cron_rejects_bad_secret`, `test_cron_get_and_post`.

## 8. Out of Scope

- Notificaciones push nativas fuera de Telegram.
- Múltiples recordatorios por día (fase 2).
- Recordatorios adaptativos por comportamiento (fase 2, requiere IA).

## 9. Open Questions

- ¿Cómo detectar que el schedule quedó deshabilitado (o pausado por GitHub tras 60 días sin actividad)? Propuesta: un heartbeat que alerte si no hubo `reminder_sent` en 2 días.
- ¿Reenviar el plan si el usuario no interactúa en X horas? Pendiente de definir.

## 10. Notas de implementación (Fase 1)

- El disparo programado corre en GitHub Actions (`scripts/remind.py` → `send_daily_reminders()`); el endpoint `GET|POST /cron/reminder` queda para disparos manuales y aplica la misma lógica.
- Cron-job.org (job `9020452`) quedó **deshabilitado**: no puede despertar una instancia free de Render dormida. Durante el cold start, Render responde un 502 HTML que cron-job.org aborta con «output too large» (status 6, issue [pschlan/cron-job.org#438](https://github.com/pschlan/cron-job.org/issues/438)) y el request nunca llega a la app, sea GET o POST.
- En modo polling el envío usa una instancia de `Bot` por ejecución (no depende del loop de la app principal).
- La respuesta devuelve `{"ok": true, "sent": N, "skipped": N, "failed": N, "writing": N}`.
- Los **sábados** (fecha local del usuario) el mismo disparo envía además la tarea de escritura semanal (una por semana; `writing_submitted_this_week` evita repetir) y la registra como `writing_assigned`. La tarea queda en `users.pending_writing` para que el bot la lea al recibir el texto.
