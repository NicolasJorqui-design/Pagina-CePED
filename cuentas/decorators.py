from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def solo_personal(vista):
    """Vista solo para el personal administrador.

    Sin sesión lleva al ingreso único (cuentas:login) y recuerda a dónde volver.
    Con sesión pero sin permisos responde 403, para no mandar al usuario a un
    ingreso que lo devolvería a la misma pantalla.
    """

    @wraps(vista)
    @login_required
    def envuelta(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return vista(request, *args, **kwargs)

    return envuelta


def redirigir_al_ingreso_unico(request):
    """Rutas de ingreso históricas: llevan al ingreso único conservando ``next``.

    El valor de ``next`` no se valida acá; lo valida el ingreso único con
    ``url_has_allowed_host_and_scheme`` antes de usarlo.
    """
    from urllib.parse import urlencode

    from django.shortcuts import redirect

    destino = redirect("cuentas:login").url
    siguiente = request.GET.get("next")
    if siguiente:
        destino = f"{destino}?{urlencode({'next': siguiente})}"
    return redirect(destino)
