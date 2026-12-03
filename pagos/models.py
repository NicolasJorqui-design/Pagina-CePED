from django.conf import settings
from django.db import models
from django.utils import timezone
from afiliacion.models import PerfilAfiliado


class PagoCuota(models.Model):
    ESTADOS_PAGO = [
        ("pendiente", "Pendiente"),
        ("aprobado", "Aprobado / Pagado"),
        ("rechazado", "Rechazado"),
        ("cancelado", "Cancelado"),
        ("anulada", "Anulada"),
    ]

    # Estados desde los que una cuota se puede anular (no se anula lo ya rechazado/cancelado/anulado).
    ESTADOS_ANULABLES = ("pendiente", "aprobado")

    MESES_CHOICES = [
        (1, "Enero"),
        (2, "Febrero"),
        (3, "Marzo"),
        (4, "Abril"),
        (5, "Mayo"),
        (6, "Junio"),
        (7, "Julio"),
        (8, "Agosto"),
        (9, "Septiembre"),
        (10, "Octubre"),
        (11, "Noviembre"),
        (12, "Diciembre"),
    ]

    afiliado = models.ForeignKey(
        PerfilAfiliado,
        # Un registro de dinero nunca se borra: un afiliado con cuotas no se puede eliminar
        # (se lo da de baja con el estado "suspendido").
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="cuotas",
        verbose_name="Afiliado",
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cuotas_registradas",
        verbose_name="Registrado por",
    )
    mes = models.PositiveSmallIntegerField(
        choices=MESES_CHOICES,
        null=True,
        blank=True,
        verbose_name="Mes",
    )
    anio = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="Año",
    )
    monto = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Monto")
    estado = models.CharField(
        max_length=20,
        choices=ESTADOS_PAGO,
        default="pendiente",
        verbose_name="Estado",
    )
    medio_pago = models.CharField(
        max_length=50,
        default="Mercado Pago",
        verbose_name="Medio de Pago",
    )
    mp_preference_id = models.CharField(
        max_length=120,
        blank=True,
        default="",
        verbose_name="ID Preferencia MP",
    )
    mp_payment_id = models.CharField(
        max_length=120,
        blank=True,
        default="",
        verbose_name="ID Pago MP",
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Registro")
    fecha_pago = models.DateTimeField(null=True, blank=True, verbose_name="Fecha de Acreditación")
    motivo_anulacion = models.TextField(blank=True, default="", verbose_name="Motivo de la anulación")
    anulado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="cuotas_anuladas",
        verbose_name="Anulada por",
    )
    autorizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="anulaciones_autorizadas",
        verbose_name="Anulación autorizada por",
    )
    fecha_anulacion = models.DateTimeField(null=True, blank=True, verbose_name="Fecha de anulación")

    class Meta:
        verbose_name = "Pago de Cuota"
        verbose_name_plural = "Pagos de Cuotas"
        ordering = ["-anio", "-mes", "-fecha_creacion"]
        constraints = [
            models.UniqueConstraint(
                fields=["afiliado", "mes", "anio"],
                condition=models.Q(estado__in=["pendiente", "aprobado"]),
                name="unique_cuota_activa_o_pagada_por_periodo",
            )
        ]

    def __str__(self):
        nombre = self.afiliado.institucion if self.afiliado else "Sin afiliado"
        return f"{nombre} - {self.get_mes_display()}/{self.anio} ({self.get_estado_display()})"

    @property
    def se_puede_anular(self):
        return self.estado in self.ESTADOS_ANULABLES

    def anular(self, motivo, anulado_por, autorizado_por):
        """Anulación lógica: el registro se conserva con quién, por qué y cuándo."""
        motivo = (motivo or "").strip()
        if not self.se_puede_anular:
            raise ValueError("Solo se pueden anular cuotas pendientes o aprobadas.")
        if not motivo:
            raise ValueError("La anulación necesita un motivo.")
        self.estado = "anulada"
        self.motivo_anulacion = motivo
        self.anulado_por = anulado_por
        self.autorizado_por = autorizado_por
        self.fecha_anulacion = timezone.now()
        self.save(update_fields=["estado", "motivo_anulacion", "anulado_por", "autorizado_por", "fecha_anulacion"])
