from django.contrib import admin

from .models import PreguntaFrecuente, Servicio


@admin.register(Servicio)
class ServicioAdmin(admin.ModelAdmin):
    list_display = ("titulo", "orden", "activo")
    list_editable = ("orden", "activo")
    search_fields = ("titulo", "descripcion")


@admin.register(PreguntaFrecuente)
class PreguntaFrecuenteAdmin(admin.ModelAdmin):
    list_display = ("pregunta", "orden", "activa")
    list_editable = ("orden", "activa")
    search_fields = ("pregunta", "respuesta")
