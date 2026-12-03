from django.conf import settings
from django.db import models


class SolicitudAfiliacion(models.Model):
    MOTIVOS_CHOICES = [
        ("ASOCIAR", "Quiero asociar a mi institución"),
        ("CONSULTA", "Consulta general"),
    ]

    ESTADOS_SOLICITUD = [
        ("pendiente", "Pendiente"),
        ("aprobada", "Aprobada"),
        ("rechazada", "Rechazada"),
    ]

    institucion = models.CharField(max_length=200, verbose_name="Institución")
    cuit = models.CharField(max_length=30, verbose_name="CUIT", blank=True, default="")
    entidad_propietaria = models.CharField(
        max_length=200, verbose_name="Entidad Propietaria", blank=True, null=True
    )
    provincia = models.CharField(max_length=100, verbose_name="Provincia", default="Salta")
    localidad = models.CharField(max_length=100, verbose_name="Localidad")
    email = models.EmailField(verbose_name="Correo Electrónico")
    telefono = models.CharField(max_length=50, verbose_name="Teléfono")
    responsable_contacto = models.CharField(
        max_length=200, verbose_name="Responsable de contacto y cargo"
    )
    motivo = models.CharField(
        max_length=20,
        choices=MOTIVOS_CHOICES,
        default="ASOCIAR",
        verbose_name="Motivo de la consulta",
    )
    mensaje = models.TextField(verbose_name="Consulta / Mensaje", blank=True, null=True)
    documentacion = models.FileField(
        upload_to="solicitudes/documentacion/",
        verbose_name="Documentación",
        blank=True,
        null=True,
    )
    imagen = models.ImageField(
        upload_to="solicitudes/imagenes/",
        verbose_name="Imagen",
        blank=True,
        null=True,
    )
    observaciones = models.TextField(verbose_name="Observaciones internas", blank=True)
    estado = models.CharField(
        max_length=20,
        choices=ESTADOS_SOLICITUD,
        default="pendiente",
        verbose_name="Estado",
    )
    procesado = models.BooleanField(default=False, verbose_name="Atendido / Procesado")
    fecha_solicitud = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Envío")

    class Meta:
        verbose_name = "Solicitud de Afiliación"
        verbose_name_plural = "Solicitudes de Afiliación"
        ordering = ["-fecha_solicitud"]

    def __str__(self):
        return f"{self.institucion} - {self.responsable_contacto}"


class PerfilAfiliado(models.Model):
    ESTADOS = [
        ("activo", "Activo"),
        ("pendiente", "Pendiente de validación"),
        ("suspendido", "Suspendido"),
    ]

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil_afiliado",
    )
    institucion = models.CharField(max_length=150)
    cuit = models.CharField(max_length=20, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default="activo")

    def __str__(self):
        return f"{self.institucion} ({self.usuario.username})"