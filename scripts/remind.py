"""Dispara el recordatorio diario (lo usa el workflow de GitHub Actions).

Se corre en el runner en lugar de pegarle al endpoint /cron/reminder en
Render: cron-job.org no puede despertar una instancia free dormida porque
durante el cold start Render responde un 502 HTML que cron-job.org aborta
("output too large", status 6) y el request nunca llega a la app. Ejecutar
el envío acá evita ese wake por completo. El endpoint sigue disponible
para disparos manuales.

El run programado (schedule) respeta la ventana local de cada usuario
([reminder_time, +4 h), validada en send_daily_reminders); un workflow_dispatch
manual desde la UI fuerza el envío para poder probar a cualquier hora.
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reminder import send_daily_reminders

if __name__ == "__main__":
    force = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
    result = send_daily_reminders(force=force)
    print(json.dumps(result))
    if result.get("failed"):
        raise SystemExit(1)
