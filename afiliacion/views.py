from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
import os

from django.contrib.auth.decorators import login_required, user_passes_test
from django.conf import settings
from django.core.exceptions import SuspiciousFileOperation
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils._os import safe_join
from django.utils.crypto import get_random_string
from .forms import SolicitudAfiliacionForm
from .models import PerfilAfiliado, SolicitudAfiliacion
from pagos.models import PagoCuota

User = get_user_model()

def solicitar_afiliacion(request):
    if request.method == "POST":
        form = SolicitudAfiliacionForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "¡Tu solicitud ha sido enviada con éxito! La comisión analizará tus datos.",
            )
            return redirect("inicio")
    else:
        form = SolicitudAfiliacionForm()

    return render(request, "afiliacion/solicitar.html", {"form": form})

def login_afiliado(request):
    if request.user.is_authenticated:
        return redirect("panel_afiliado")

    if request.method == "POST":
        identificador = request.POST.get("usuario", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(request, username=identificador, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, "Sesión iniciada correctamente.")
            next_url = request.GET.get("next") or "panel_afiliado"
            return redirect(next_url)

        messages.error(request, "Usuario o contraseña incorrectos.")

    return render(request, "afiliacion/login_afiliado.html")

def logout_afiliado(request):
    logout(request)
    messages.info(request, "Cerraste sesión.")
    return redirect("login_afiliado")

@login_required(login_url="login_afiliado")
def panel_afiliado(request):
    perfil = PerfilAfiliado.objects.filter(usuario=request.user).first()
    cuotas = PagoCuota.objects.filter(afiliado=perfil)[:5] if perfil else []
    return render(
        request,
        "afiliacion/panel_afiliado.html",
        {"perfil": perfil, "cuotas": cuotas},
    )

def _es_admin(user):
    return user.is_authenticated and user.is_staff

@user_passes_test(_es_admin, login_url="login_admin")
def gestion_solicitudes(request):
    solicitudes = SolicitudAfiliacion.objects.all()
    return render(
        request,
        "afiliacion/gestion_solicitudes.html",
        {"solicitudes": solicitudes},
    )

@user_passes_test(_es_admin, login_url="login_admin")
def aprobar_solicitud(request, pk):
    solicitud = get_object_or_404(SolicitudAfiliacion, pk=pk)
    if request.method == "POST":
        solicitud.estado = "aprobada"
        solicitud.procesado = True
        solicitud.save()

        correo = solicitud.email.strip().lower()
        usuario = User.objects.filter(email__iexact=correo).first()
        clave_temporal = None
        if usuario is None:
            clave_temporal = get_random_string(12)
            usuario = User.objects.create_user(
                username=correo,
                email=correo,
                password=clave_temporal,
                is_active=True,
                estado="aprobado",
            )

        PerfilAfiliado.objects.get_or_create(
            usuario=usuario,
            defaults={
                "institucion": solicitud.institucion,
                "cuit": solicitud.cuit,
                "estado": "activo",
            },
        )

        mensaje = f"Solicitud de {solicitud.institucion} aprobada. Usuario habilitado: {usuario.username}."
        if clave_temporal:
            mensaje += f" Contraseña temporal (entregarla al responsable): {clave_temporal}"
        messages.success(request, mensaje)
    return redirect("gestion_solicitudes")

@user_passes_test(_es_admin, login_url="login_admin")
def rechazar_solicitud(request, pk):
    solicitud = get_object_or_404(SolicitudAfiliacion, pk=pk)
    if request.method == "POST":
        solicitud.estado = "rechazada"
        solicitud.procesado = True
        solicitud.save()
        messages.warning(request, f"Solicitud de {solicitud.institucion} rechazada.")
    return redirect("gestion_solicitudes")

@user_passes_test(_es_admin, login_url="login_admin")
def adjunto_solicitud(request, ruta):
    """Documentación e imágenes de las solicitudes: solo las ve el personal administrador."""
    base = safe_join(settings.MEDIA_ROOT, "solicitudes")
    try:
        archivo = safe_join(base, ruta)  # lanza error si la ruta sale de "solicitudes"
    except SuspiciousFileOperation:
        raise Http404
    if not os.path.isfile(archivo):
        raise Http404
    return FileResponse(open(archivo, "rb"))
