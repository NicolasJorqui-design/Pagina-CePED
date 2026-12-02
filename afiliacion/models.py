from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone


class SolicitudAfiliacion(models.Model):
    """Solicitud de afiliación o consulta recibida desde el sitio (HU05 y HU06)."""

    class Motivo(models.TextChoices):
        ASOCIAR = "asociar", "Quiero asociar a mi institución"
        CONSULTA = "consulta", "Consulta general"

    institucion = models.CharField("institución", max_length=150)
    entidad_propietaria = models.CharField("entidad propietaria", max_length=150, blank=True)
    provincia = models.CharField(max_length=60, blank=True)
    localidad = models.CharField(max_length=80, blank=True)
    email = models.EmailField("correo electrónico")
    telefono = models.CharField(
        "teléfono",
        max_length=30,
        blank=True,
        validators=[
            RegexValidator(
                r"^[0-9+()\-\s]{6,30}$",
                "Ingresá un teléfono válido: solo números, espacios y los signos + - ( ).",
            )
        ],
    )
    responsable_contacto = models.CharField("responsable de contacto y cargo", max_length=150)
    motivo = models.CharField(max_length=10, choices=Motivo.choices, default=Motivo.ASOCIAR)
    mensaje = models.TextField(blank=True, max_length=2000)
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    atendida = models.BooleanField(default=False)
    atendida_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="solicitudes_atendidas",
    )
    fecha_atencion = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-fecha_solicitud", "-pk"]
        verbose_name = "solicitud o consulta"
        verbose_name_plural = "solicitudes y consultas"

    def __str__(self):
        return f"{self.institucion} ({self.get_motivo_display()})"

    def marcar_atendida(self, usuario):
        self.atendida = True
        self.atendida_por = usuario
        self.fecha_atencion = timezone.now()
        self.save(update_fields=["atendida", "atendida_por", "fecha_atencion"])

    def reabrir(self):
        self.atendida = False
        self.atendida_por = None
        self.fecha_atencion = None
        self.save(update_fields=["atendida", "atendida_por", "fecha_atencion"])
