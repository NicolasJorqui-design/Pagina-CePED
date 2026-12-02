"""Configuración común de las pruebas: sin redirección a HTTPS y sin manifiesto de estáticos."""

from django.test import override_settings

entorno_de_pruebas = override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}
    },
)
