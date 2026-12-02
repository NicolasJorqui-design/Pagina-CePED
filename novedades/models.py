from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Noticia(models.Model):
    """Noticia o evento de CePED (HU04). Los eventos llevan además la fecha en que ocurren."""

    class Tipo(models.TextChoices):
        NOTICIA = "noticia", "Noticia"
        EVENTO = "evento", "Evento"

    titulo = models.CharField("título", max_length=200)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.NOTICIA)
    resumen = models.CharField("resumen corto", max_length=300)
    contenido = models.TextField("contenido completo", max_length=8000)
    fecha_publicacion = models.DateField("fecha de publicación", default=timezone.localdate)
    fecha_evento = models.DateField(
        "fecha del evento",
        null=True,
        blank=True,
        help_text="Solo para eventos: día en que se realiza.",
    )
    publicada = models.BooleanField(
        default=True, help_text="Si se desmarca, no se muestra en el sitio público."
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="novedades_creadas"
    )
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="novedades_actualizadas"
    )
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fecha_publicacion", "-pk"]
        verbose_name = "noticia o evento"
        verbose_name_plural = "noticias y eventos"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(tipo="noticia") | models.Q(fecha_evento__isnull=False),
                name="evento_con_fecha",
            )
        ]

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        return reverse("novedades:detalle", args=[self.pk])
