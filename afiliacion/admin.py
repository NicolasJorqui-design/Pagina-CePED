from django.contrib import admin
from .models import SolicitudAfiliacion
from .models import PerfilAfiliado

@admin.register(SolicitudAfiliacion)
class SolicitudAfiliacionAdmin(admin.ModelAdmin):
    list_display = ('institucion', 'responsable_contacto', 'email', 'provincia', 'fecha_solicitud', 'procesado')
    list_filter = ('procesado', 'motivo', 'provincia')
    search_fields = ('institucion', 'responsable_contacto', 'email')

@admin.register(PerfilAfiliado)
class PerfilAfiliadoAdmin(admin.ModelAdmin):
    list_display = ("institucion", "usuario", "cuit", "estado")
    list_filter = ("estado",)
    search_fields = ("institucion", "usuario__username", "usuario__email", "cuit")