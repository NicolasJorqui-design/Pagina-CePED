from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from afiliacion.views import adjunto_solicitud

urlpatterns = [
    # Los adjuntos de las solicitudes son privados: solo los sirve esta vista, nunca el proxy.
    path("media/solicitudes/<path:ruta>", adjunto_solicitud, name="adjunto_solicitud"),
    path("admin/", admin.site.urls),
    path("cuentas/", include("cuentas.urls")),
    path("", include("inicio.urls")),  # panel interno y comprobación de salud
    path("", include("core.urls")),
    path("afiliacion/", include("afiliacion.urls")),
    path("novedades/", include("novedades.urls")),
    path("pagos/", include("pagos.urls")),
]
admin.site.site_header = "Administración de CePED"
admin.site.site_title = "Administración"

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
