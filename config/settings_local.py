"""Ejecución local SIN Docker, solo para desarrollar en tu computadora (usa SQLite).

No es la configuración de entrega: el proyecto se entrega y se evalúa con Docker y PostgreSQL.
Uso:  python manage.py runserver --settings=config.settings_local
"""

import os

os.environ.setdefault("DJANGO_SECRET_KEY", "clave-solo-para-desarrollo-local-" + "x" * 40)
os.environ.setdefault("DJANGO_DEBUG", "True")

from .settings import *  # noqa: E402,F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db_local.sqlite3",
    }
}
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
