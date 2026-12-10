"""Dispara el recordatorio diario (lo usa el workflow de GitHub Actions).

Se corre en el runner en lugar de pegarle al endpoint /cron/reminder en
Render: cron-job.org no puede despertar una instancia free dormida porque
durante el cold start Render responde un 502 HTML que cron-job.org aborta
("output too large", status 6) y el request nunca llega a la app. Ejecutar
el envío acá evita ese wake por completo. El endpoint sigue disponible
para disparos manuales.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reminder import send_daily_reminders

if __name__ == "__main__":
    result = send_daily_reminders()
    print(json.dumps(result))
    if result.get("failed"):
        raise SystemExit(1)
