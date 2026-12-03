from django.contrib import admin

from .models import PagoCuota


@admin.register(PagoCuota)
class PagoCuotaAdmin(admin.ModelAdmin):
    """Solo consulta: las cuotas no se editan ni se borran desde el administrador.

    El estado lo fija Mercado Pago y la anulación se hace desde la gestión de cuotas,
    donde queda registrado el motivo, quién anula, quién autoriza y cuándo.
    """

    list_display = ("afiliado", "mes", "anio", "monto", "estado", "fecha_pago", "fecha_anulacion")
    list_filter = ("estado", "anio", "mes")
    search_fields = ("afiliado__institucion", "mp_payment_id", "mp_preference_id")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
