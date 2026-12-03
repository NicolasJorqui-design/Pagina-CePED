from django.db import models


class Servicio(models.Model):
    """Servicio o beneficio que CePED ofrece a sus asociados."""

    ICONOS = [
        ("bi-mortarboard-fill", "Capacitación"),
        ("bi-shield-check", "Representación"),
        ("bi-people-fill", "Comunidad"),
        ("bi-journal-text", "Recursos"),
        ("bi-chat-dots", "Asesoramiento"),
        ("bi-calendar-event", "Eventos"),
    ]

    titulo = models.CharField("título", max_length=120)
    descripcion = models.TextField("descripción", max_length=600)
    icono = models.CharField(max_length=40, choices=ICONOS, default="bi-journal-text")
    orden = models.PositiveSmallIntegerField(default=1)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["orden", "titulo"]
        verbose_name = "servicio o beneficio"
        verbose_name_plural = "servicios y beneficios"

    def __str__(self):
        return self.titulo


class PreguntaFrecuente(models.Model):
    """Pregunta y respuesta de la sección Preguntas frecuentes."""

    pregunta = models.CharField(max_length=200)
    respuesta = models.TextField(max_length=1500)
    orden = models.PositiveSmallIntegerField(default=1)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ["orden", "pk"]
        verbose_name = "pregunta frecuente"
        verbose_name_plural = "preguntas frecuentes"

    def __str__(self):
        return self.pregunta
