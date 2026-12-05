# tg-tutor

Bot de Telegram para estudiar ruso (specs en `docs/specs/`).

## Setup

```bash
uv sync
```

Copiar las variables de Neon a `.env` (`DATABASE_URL`, etc.) y agregar:

```
TELEGRAM_BOT_TOKEN=123456:ABC...
```

## Probar la conexión

```bash
uv run python db.py   # SELECT version() en Neon
uv run python bot.py  # polling; escribir /start al bot
```

El `/start` responde con el estado de la conexión a Neon.
