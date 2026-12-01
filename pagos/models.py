from django.db import models


class PagoCuota(models.Model):
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("aprobado", "Aprobado"),
        ("rechazado", "Rechazado"),
    ]

    institucion = models.CharField(max_length=150)
    email = models.EmailField()
    periodo = models.CharField(max_length=20)  # Ej: "2026-12"
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    preference_id = models.CharField(max_length=120, blank=True)
    mp_payment_id = models.CharField(max_length=120, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default="pendiente")
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.institucion} - {self.periodo} ({self.get_estado_display()})"