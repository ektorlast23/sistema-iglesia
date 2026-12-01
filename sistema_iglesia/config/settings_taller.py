"""Ajustes para el taller de capacitación (Semana 13).

El taller escribe miembros, eventos, asistencias y préstamos, y cada grupo
debe encontrar el mismo estado inicial. Por eso usa un archivo SQLite aparte,
que se reconstruye con ``SEMANA_13/02_AMBIENTE/preparar_taller.py``.

No toca ``cursor_demo`` ni la base de las sesiones de usabilidad: la base del
taller es ``db_taller.sqlite3``.
"""

from .settings import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db_taller.sqlite3",
    }
}
