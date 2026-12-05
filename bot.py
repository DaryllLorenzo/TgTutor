"""Bot mínimo de TG Tutor.

/start comprueba la conexión con Neon y responde.
Arrancar:
    uv run python bot.py
"""

import os

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, ApplicationBuilder, CommandHandler, ContextTypes

from db import get_connection

load_dotenv()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Responde al /start e incluye el estado de Neon."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                cur.fetchone()
        db_status = "Neon OK ✅"
    except Exception as exc:
        db_status = f"Neon FAIL ❌ ({type(exc).__name__})"

    await update.message.reply_text(
        f"Hola 👋 soy TG Tutor.\nBase de datos: {db_status}"
    )


def build_app() -> Application:
    """Construye la app con el token del .env."""
    app = ApplicationBuilder().token(os.environ["TELEGRAM_BOT_TOKEN"]).build()
    app.add_handler(CommandHandler("start", start))
    return app


if __name__ == "__main__":
    build_app().run_polling()
