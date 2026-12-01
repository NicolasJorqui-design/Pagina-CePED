from django.db import models

class Noticia(models.Model):
    TIPOS = [
        ("noticia", "Noticia / Novedad"),
        ("evento", "Próximo Evento"),
    ]

    titulo = models.CharField(max_length=200)
    tipo = models.CharField(max_length=20, choices=TIPOS, default="noticia")
    resumen = models.TextField(max_length=350)
    contenido = models.TextField()
    imagen = models.ImageField(upload_to="novedades/", blank=True, null=True)
    fecha_evento = models.DateField(blank=True, null=True)
    fecha_publicacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_publicacion"]

    def __str__(self):
        return f"[{self.get_tipo_display()}] {self.titulo}"