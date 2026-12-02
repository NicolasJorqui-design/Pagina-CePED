from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/", include("cuentas.urls")),
    path("novedades/", include("novedades.urls")),
    path("afiliacion/", include("afiliacion.urls")),
    path("", include("inicio.urls")),  # panel interno y comprobación de salud
    path("", include("sitio.urls")),  # sitio público
]
admin.site.site_header = "Administración de CePED"
admin.site.site_title = "Administración"
