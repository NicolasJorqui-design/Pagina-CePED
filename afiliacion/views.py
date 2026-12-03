from django.contrib import messages
from django.contrib.auth import get_user_model, logout
import os

from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.core.exceptions import SuspiciousFileOperation
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils._os import safe_join
from django.utils.crypto import get_random_string
from cuentas.decorators import redirigir_al_ingreso_unico, solo_personal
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
    """Ruta histórica: el ingreso es único (cuentas:login) y lleva a cada rol a su panel."""
    return redirigir_al_ingreso_unico(request)

def logout_afiliado(request):
    logout(request)
    messages.info(request, "Cerraste sesión.")
    return redirect("cuentas:login")

@login_required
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

@solo_personal
def gestion_solicitudes(request):
    solicitudes = SolicitudAfiliacion.objects.all()
    return render(
        request,
        "afiliacion/gestion_solicitudes.html",
        {"solicitudes": solicitudes},
    )

@solo_personal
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

@solo_personal
def rechazar_solicitud(request, pk):
    solicitud = get_object_or_404(SolicitudAfiliacion, pk=pk)
    if request.method == "POST":
        solicitud.estado = "rechazada"
        solicitud.procesado = True
        solicitud.save()
        messages.warning(request, f"Solicitud de {solicitud.institucion} rechazada.")
    return redirect("gestion_solicitudes")

@solo_personal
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
