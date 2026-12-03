from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render, resolve_url
from django.views.decorators.http import require_POST
from .forms import RegistroForm, AccesoForm
from .models import Usuario
from .services import resolver_solicitud


class AccesoView(LoginView):
    """Ingreso único del sitio: cada usuario termina en el panel que le corresponde.

    Si la URL trae un ``next`` seguro (mismo sitio) se respeta; si no, las
    instituciones afiliadas van a su panel y el personal al panel interno.
    """

    template_name = "cuentas/login.html"
    authentication_form = AccesoForm
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        usuario = self.request.user
        if hasattr(usuario, "perfil_afiliado") and not usuario.is_staff:
            return resolve_url("panel_afiliado")
        return resolve_url("inicio:home")


def registro(request):
    if request.user.is_authenticated:
        return redirect("inicio:home")
    form = RegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error(
                None, "El usuario o correo ya fue registrado. Revisá los datos."
            )
        else:
            return redirect("cuentas:pendiente")
    return render(request, "cuentas/registro.html", {"form": form})


def pendiente(request):
    return render(request, "cuentas/pendiente.html")


@login_required
def solicitudes(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    return render(
        request,
        "cuentas/solicitudes.html",
        {
            "solicitudes": Usuario.objects.filter(estado="pendiente").order_by(
                "date_joined"
            )
        },
    )


@login_required
@require_POST
def resolver(request, pk):
    if not request.user.is_superuser:
        raise PermissionDenied
    get_object_or_404(Usuario, pk=pk)
    accion = request.POST.get("accion")
    if accion not in ("aprobar", "rechazar"):
        raise PermissionDenied
    changed = resolver_solicitud(
        usuario_id=pk, aprobar=accion == "aprobar", administrador=request.user
    )
    messages.success(
        request,
        "Solicitud resuelta." if changed else "La solicitud ya había sido resuelta.",
    )
    return redirect("cuentas:solicitudes")
