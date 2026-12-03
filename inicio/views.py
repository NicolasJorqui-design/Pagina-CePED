from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render

from afiliacion.models import SolicitudAfiliacion
from novedades.models import Noticia
from pagos.models import PagoCuota


@login_required
def home(request):
    """Panel interno: resumen de lo que hay para hacer."""
    if hasattr(request.user, "perfil_afiliado") and not request.user.is_staff:
        raise PermissionDenied  # las instituciones afiliadas usan su propio panel
    Usuario = get_user_model()
    pendientes = SolicitudAfiliacion.objects.filter(estado="pendiente")
    contexto = {
        "noticias": Noticia.objects.filter(tipo="noticia").count(),
        "eventos": Noticia.objects.filter(tipo="evento").count(),
        "solicitudes_pendientes": pendientes.count(),
        "cuotas_pendientes": PagoCuota.objects.filter(estado="pendiente").count(),
        "recientes": pendientes[:5],
        "accesos_pendientes": (
            Usuario.objects.filter(estado="pendiente").count() if request.user.is_superuser else None
        ),
    }
    return render(request, "inicio/home.html", contexto)


def salud(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:  # noqa: BLE001
        return JsonResponse({"estado": "no disponible"}, status=503)
    return JsonResponse({"estado": "ok"})
