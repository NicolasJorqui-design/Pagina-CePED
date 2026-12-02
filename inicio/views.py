from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render

from afiliacion.models import SolicitudAfiliacion
from novedades.models import Noticia


@login_required
def home(request):
    """Panel interno: resumen de lo que hay para hacer."""
    Usuario = get_user_model()
    pendientes = SolicitudAfiliacion.objects.filter(atendida=False)
    contexto = {
        "noticias": Noticia.objects.filter(tipo=Noticia.Tipo.NOTICIA).count(),
        "eventos": Noticia.objects.filter(tipo=Noticia.Tipo.EVENTO).count(),
        "solicitudes_pendientes": pendientes.count(),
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
