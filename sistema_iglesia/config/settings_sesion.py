"""Ajustes para las sesiones de usabilidad (Semana 11).

Las sesiones con personas escriben datos (miembros, asistencias, préstamos) y
cada participante debe empezar desde el mismo estado. Por eso se usa un archivo
SQLite aparte, que se borra y se reconstruye antes de cada sesión.

La aplicación es la misma y el login sigue siendo obligatorio; solo cambia el
motor de base de datos, que no influye en la interfaz que se está evaluando.
"""

from .settings import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db_sesion.sqlite3",
    }
}
