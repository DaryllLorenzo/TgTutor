# tg-tutor

Bot de Telegram para estudiar ruso en sesiones cortas (5 bloques de 5 min) con recordatorio diario, repetición espaciada y gamificación. **Contenido fijo + IA (OpenRouter)**: la IA se usa sólo para texto libre (tema sugerido + corrección), no para generar ejercicios.

## Stack

- Python 3.14 + `python-telegram-bot` (modo polling)
- Neon Postgres: `DATABASE_URL`
- Render Web Service (free) en `https://tgtutor-1.onrender.com`
- GitHub Actions (`reminder-cron.yml`): disparo del recordatorio (cada 15 min, 04:00–07:45 `America/Bogota`); el envío corre en el runner y respeta la ventana local del usuario
- `uv` para dependencias y entorno

## Fase 1: qué se cubre

1. **Recordatorio diario** — en la ventana local del usuario `[reminder_time, reminder_time+4h)` (default de uso: 04:00–08:00; se cambia con `/config hora`) llega un mensaje con el plan del día y un ejercicio de calentamiento. La ventana la valida el código en la zona horaria del usuario, así un run retrasado de GitHub Actions fuera de ventana no envía nada. Se envía una sola vez al día; si ya estudiaste, no se envía el plan.
2. **Plan de 5 bloques** — conjugación, casos, verbos, vocabulario y oraciones. Cinco bloques de 5 minutos.
3. **Repetición espaciada + maestría** — cada respuesta actualiza una tarjeta: correcto alarga el intervalo, incorrecto lo reinicia a 1 día. "Lo que toca hoy" se ordena por fecha de repaso; cuando una tarjeta se domina (4+ aciertos, precisión ≥85%, intervalo ≥21 días) deja de salir a diario y vuelve sólo como repaso de mantenimiento. El detalle está en `docs/specs/UC-002-repeticion-espaciada.md`.
4. **Usuarios y ajustes** — `/start` registra al usuario; `/config` ajusta zona horaria, hora del recordatorio e idioma de la interfaz.
5. **Idioma objetivo** — fase 1 solo ruso (`ru`), con la estructura preparada para agregar más idiomas sin mezclar contenido ni perder progreso.
6. **Ejercicios** — cuatro tipos: `fill_blank`, `multiple_choice`, `multiple_select` y `free_text` con comparación normalizada (sin IA).
7. **Gamificación** — XP por respuesta correcta, niveles por skill, racha actual y máxima, días practicados y `/perfil`.

### Materiales de estudio (`docs/materiales/`)

Guías de consulta en texto plano: género, plural, prefijos, sufijos, casos gramaticales, números, tiempos verbales, formas personales, "to have" (`У меня есть`), compras, localizaciones, estructuras frecuentes y repaso general. Todas empiezan con una ficha de aprendizaje homogénea; índice en `INDICE.txt`.

## Fase 2: IA (parcial)

**Ya con IA (OpenRouter):** la IA se usa **sólo para texto libre**, no para generar ejercicios del pool.
- Con `/textoia` la IA te propone un tema con palabras obligatorias y un mínimo de palabras; vos escribís, y la IA te corrige (feedback + versión corregida + score). Todo queda guardado en BD.
- Con `/oracionia` la IA te da 4 palabras rusas y vos armás una oración con todas; la IA corrige, te dice si faltó alguna palabra y te da sugerencias de mejora.

El modelo es configurable (`OPENROUTER_MODEL`, default `nvidia/nemotron-3.5-lightning:free`) y es best-effort: si la IA falla, el flujo tradicional sigue.

Queda afuera: planes adaptativos por comportamiento, traducción automática, recordatorios inteligentes, audio/pronunciación, insignias, ranking, multiidioma real ni login web.

## Estructura

```
bot.py                  handlers de Telegram + /health + /cron/reminder
db.py                   conexión a Neon con psycopg
repositories.py         usuarios, intentos y tarjetas (UC-003/005/002)
practice.py             selección, formato y evaluación de ejercicios
srs.py                  reglas de maestría y repaso de mantenimiento (UC-002)
normalize.py            normalizadores de respuestas
ai.py                   cliente OpenRouter (sugerir tema + corregir texto libre; palabras + corregir oración)
schema.sql              contrato de tablas (users, exercises, cards, events, ...)
scripts/build_exercises.py  .md → SQL idempotente
docs/specs/             UC-001 a UC-009 (contrato de comportamiento)
docs/materiales/        guías de estudio + INDICE.txt
docs/ejercicios/        sets de ejercicios en .md + _TEMPLATE.md (incluye genero/, plural/, prefijos/ y sufijos/)
voices/Любава/          15 mp3 + Любава.md (textos, traducción y probabilidades)
.github/workflows/      reminder-cron.yml (recordatorio programado en el runner) + reminder.yml y keepalive.yml (manuales)
```

### Comandos del bot

| Comando | Descripción |
| :--- | :--- |
| `/start` | Registra al usuario y muestra el menú principal. |
| `/config` | Ver o cambiar ajustes: `tz`, `hora`, `recordatorio`, `idioma`. |
| `/practicar` | Trae el siguiente ejercicio (primero las tarjetas que tocan hoy). |
| `/genderandplurals` | Serie de género y plural: 3 opciones para el género y plural escrito con pista. No sale en `/practicar`; suma XP. |
| `/prefijosysufijos` | Serie de prefijos y sufijos: completar la palabra, elegir el afijo o escribir la derivada. No sale en `/practicar`; suma XP. `/sufijos` funciona como alias. |
| `/progreso` | Muestra el progreso del día: práctica sobre el tope, aciertos, errores y puntaje total (práctica + género/plural + prefijos/sufijos). |
| `/perfil` | Perfil con nivel, XP, racha, nivel por skill y estadísticas de escritura. |
| `/escribir` | Propone una tarea de escritura (~100 palabras) y guarda tu texto. |
| `/textoia` | La IA te sugiere un tema con requisitos; escribís y te corrige. |
| `/oracionia` | La IA te da 4 palabras y vos formás una oración con todas; te corrige y sugiere mejoras. |
| `/vocabulary n` | Muestra `n` palabras al azar del pool de vocabulario (ruso cirílico + pronunciación con acento, tipo y género). Incluye un botón para ver las traducciones al español. |
| `/textos` | Lista tus textos, lee uno completo o exporta todo a un `.txt`. |

Cada respuesta muestra su `skill` (conjugacion, casos, verbos, vocabulario u oraciones); el dato se persiste en `exercise_attempts.skill` para estadísticas históricas. Los ejercicios de selección (`multiple_choice` / `multiple_select`) se responden con botones; los de `free_text` se escriben como mensaje. El feedback muestra el acumulado real del día (respuestas, ✅ aciertos, ❌ errores y 🎯 puntaje `aciertos/total`), sumando `/practicar` y `/genderandplurals`.

La **sesión en curso** se guarda en `practice_sessions`: si Render se reinicia o se corta la conexión, el bot retoma el mismo ejercicio (y la selección parcial de `multiple_select`, la pista y los contadores de género/plural) en vez de olvidar qué estabas respondiendo. Al retomar, el feedback recuerda el prompt del ejercicio.

`/genderandplurals` arma una serie aparte con 120 ejercicios (60 palabras × género + plural): te muestra la palabra en ruso con su significado en español, elegís masculino/femenino/neutro con 3 botones o escribís el plural (con **💡 Pista**). Cada respuesta suma XP a las skills `genero` y `plural`, se registra en `exercise_attempts` + `cards` y actualiza la sesión. No repite un ejercicio ya visto en el día local; si ya viste todos, responde «🎉 ¡Wow! Has terminado todos los ejercicios de hoy» con el resumen (bien/mal) y «regresa mañana». Cada feedback trae **Siguiente** y **Terminar**, y muestra el resumen de la sesión y del día. Estos ejercicios viven en sets con `en_practica: false`, así que nunca aparecen en `/practicar` (para incorporarlos en el futuro: cambiá el flag a `true` en el `.md` y volvé a aplicar el SQL).

`/prefijosysufijos` funciona igual que `/genderandplurals`, pero con 66 ejercicios sobre la formación de palabras: 30 de prefijos (`skill = prefijos`) y 36 de sufijos (`skill = sufijos`). Los ejercicios piden elegir el afijo correcto, completar una palabra con un hueco, escribir la derivada o seleccionar varias opciones. También viven en sets con `en_practica: false`, suman XP y comparten los contadores de sesión con la serie anterior, que se reinician al cambiar de serie. `/sufijos` sigue disponible como alias.

`/escribir` propone un tema con palabras obligatorias y un mínimo de ~100 palabras; el texto se guarda siempre en `writing_submissions`. Los sábados el recordatorio envía automáticamente una tarea de escritura semanal (una por semana). Con `/textoia` la IA genera el tema y luego corrige tu redacción; el resultado (texto, score, feedback y versión corregida) queda guardado. Con `/oracionia` la IA te da 4 palabras rusas y una consigna; respondés con una oración que las use todas y la IA te dice si es correcta, te da la versión corregida y hasta 4 sugerencias de mejora. Con `/textos` ves tus últimos textos, lees uno completo o exportás todo a un `.txt` para compartir; `/perfil` muestra estadísticas de escritura (total, promedio, máximo y últimas longitudes) para ver tu progreso.

Fase 1 es de uso personal: el bot sólo atiende al usuario configurado en `ADMIN_TELEGRAM_ID`. La pista se muestra sólo al tocar **💡 Pista**, y un ejercicio ya respondido no se repite en el mismo día local.

El **tope diario** de `/practicar` es `DAILY_LIMIT` (default `20`): al alcanzarlo el bot responde "Ya practicaste suficiente por hoy. Descansa ❤️" y no envía más ejercicios ese día. Se ajusta sólo con la variable de entorno, sin tocar código.

La **maestría** se ajusta con `MASTERY_MIN_SCORE` (4), `MASTERY_MIN_CORRECT` (4), `MASTERY_MIN_ACCURACY` (0.85), `MASTERY_MIN_INTERVAL` (21 días), `MASTERY_MIN_EASE` (2.5), `MASTERY_INTERVAL_DAYS` (90) y `MASTERY_MAX_INTERVAL` (365). Una tarjeta dominada sale del pool diario y vuelve sólo cada ~90 días; un fallo la devuelve al pool. `/progreso` muestra cuántos ejercicios llevás dominados.

### Recordatorio: GitHub Actions

El disparo del recordatorio vive en **GitHub Actions**: el workflow `reminder-cron.yml` corre cada 15 min (04:00–07:45 `America/Bogota` = 09–12 UTC) y ejecuta `scripts/remind.py`, que llama a `send_daily_reminders()` en el runner (Neon + Telegram directos, sin pasar por Render). Requiere los secrets `DATABASE_URL` y `TELEGRAM_BOT_TOKEN`. El schedule de GitHub es best-effort (puede dropear/retrasar runs — pasó el 2026-12-12, con un run a las 18:54 Bogotá), por eso la ventana `[reminder_time, reminder_time+4h)` se valida en el código por usuario y fuera de ventana el run no envía nada (`outside_window` en el resultado). Un `workflow_dispatch` manual fuerza el envío para pruebas.

No se usa cron-job.org (job `9020452` deshabilitado): no puede despertar una instancia free de Render dormida. Durante el cold start, Render responde un 502 HTML que cron-job.org aborta («output too large», issue [pschlan/cron-job.org#438](https://github.com/pschlan/cron-job.org/issues/438)) y el request nunca llega a la app, sea GET o POST.

El endpoint `GET`/`POST /cron/reminder` (con `Authorization: Bearer <CRON_SECRET>`) queda disponible para disparos manuales; el workflow `reminder.yml` lo usa como fallback. El `GET` manual sí despierta la instancia: Render lo retiene durante el cold start y lo ejecuta al estar lista.

## Pipeline de ejercicios

Un `.md` = un set; un heading `## <id>` = un ejercicio. El ID es estable y nunca se cambia.

El SQL usa `ON CONFLICT (id)` y, para lo que desaparece del `.md`, `activo = false` (nunca `DELETE`) para no perder tarjetas ni progreso. El frontmatter acepta `en_practica: false` para que un set viva sólo en un comando propio (por ejemplo `/genderandplurals`) y no en `/practicar`. Flujo completo:

```bash
uv run python scripts/build_exercises.py --check    # valida los .md
uv run python scripts/build_exercises.py            # genera build/exercises.sql (build/ está en .gitignore)

uv run python scripts/build_voices.py --check       # valida el manifiesto de voces
uv run python scripts/build_voices.py               # genera build/voices.sql

psql "$DATABASE_URL" -f schema.sql                  # crea las tablas (una sola vez)
psql "$DATABASE_URL" -f build/exercises.sql         # upserts + reconciliación (idempotente)
psql "$DATABASE_URL" -f build/voices.sql            # 15 voces de Любава (idempotente)
```

### Voces de Любава

Se envían de vez en cuando, con `VOICE_BASE_CHANCE` (default `0.03`) y un descanso mínimo de `VOICE_COOLDOWN_DAYS` (default `7`, aprox. una vez por semana). La categoría depende del contexto: `excellent`, `encouragement`, `welcome_back`, `normal` o `progress`. Textos, traducciones, pesos y audio están documentados en `voices/Любава/Любава.md`.

Para probar sin esperar, poné `TEST_AUDIO=true`: `/start` envía un audio de inmediato. Si es `false` o no existe, no hace nada.

> Un solo bot activo a la vez: si el bot local está corriendo mientras Render también hace polling, Telegram devuelve `Conflict`. Pará el proceso local o usá `TEST_AUDIO=true` sólo en una instancia.

## Setup y prueba

```bash
uv sync
```

`.env` (no versionado):

```
DATABASE_URL=postgresql://...
TELEGRAM_BOT_TOKEN=123456:ABC...
CRON_SECRET=...
ADMIN_TELEGRAM_ID=123456789
DAILY_LIMIT=20
VOICE_BASE_CHANCE=0.03
VOICE_COOLDOWN_DAYS=7
TEST_AUDIO=false
MASTERY_MIN_SCORE=4
MASTERY_MIN_CORRECT=4
MASTERY_MIN_ACCURACY=0.85
MASTERY_MIN_INTERVAL=21
MASTERY_MIN_EASE=2.5
MASTERY_INTERVAL_DAYS=90
MASTERY_MAX_INTERVAL=365
OPEN_ROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=nvidia/nemotron-3.5-lightning:free
```

```bash
uv run python db.py   # SELECT version() en Neon
uv run python bot.py  # polling; /start al bot
```

En Render cargar `DATABASE_URL`, `TELEGRAM_BOT_TOKEN` y `CRON_SECRET` como variables de entorno. En GitHub Actions, `CRON_SECRET` con el mismo valor.

## Estado actual

Implementados los UC 001 a 009: alta y ajustes (UC-003), ejercicios y evaluación (UC-005), repetición espaciada (UC-002), recordatorio real vía `/cron/reminder` (UC-001, con tarea de escritura semanal los sábados), perfil con XP/rachas/niveles (UC-006, con reset diario de racha y aviso de subida de nivel), serie de género/plural (UC-007), serie de sufijos (UC-008), oración con IA (UC-009) y escritura larga guardada en BD.

Hay 306 ejercicios activos: 120 del pool de práctica (24 sets × 5) cubriendo las 5 skills originales —incluidos 4 sets nuevos de vida diaria: comida, ciudad, frases de conversación y rutina—, 120 de género/plural (60 palabras × 2), 30 de prefijos (5 sets × 6) y 36 de sufijos (6 sets × 6); los tres últimos grupos tienen `en_practica = false` para `/genderandplurals` y `/prefijosysufijos`. Los textos de `/escribir` se guardan en `writing_submissions` con `source` (`free` o `weekly`) y se pueden revisar/exportar con `/textos`.

**IA (OpenRouter):** se usa **sólo para texto libre** (no genera ejercicios del pool). Con `/textoia` la IA propone un tema con palabras obligatorias y un mínimo; escribís y la IA corrige (score + feedback + versión corregida). Con `/oracionia` la IA da 4 palabras y corrige la oración que el estudiante arma con ellas (correcto, score, versión corregida y sugerencias). Los textos largos quedan guardados en `writing_submissions` (columnas `ai_*`, `source='ai'`); las oraciones se guardan sólo como eventos (`ai_sentence_task_sent`, `ai_sentence_graded`). Modelo configurable `OPENROUTER_MODEL` (default `nvidia/nemotron-3.5-lightning:free`); best-effort: si la IA falla, el flujo tradicional sigue. Requiere `OPEN_ROUTER_API_KEY` en Render.

Antes de arrancar el bot hay que aplicar `schema.sql` y `build/exercises.sql` en Neon (ver arriba). `schema.sql` es idempotente y migra la columna `skill` de intentos ya existentes.
