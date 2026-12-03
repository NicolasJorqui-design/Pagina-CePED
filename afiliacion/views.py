from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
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

        usuario, creado = User.objects.get_or_create(
            username=solicitud.email,
            defaults={"email": solicitud.email},
        )
        if creado:
            clave_inicial = (solicitud.cuit or "").replace("-", "").strip() or "ceped2026"
            usuario.set_password(clave_inicial)
            usuario.save()

        PerfilAfiliado.objects.get_or_create(
            usuario=usuario,
            defaults={
                "institucion": solicitud.institucion,
                "cuit": solicitud.cuit,
                "estado": "activo",
            },
        )

        messages.success(
            request,
            f"Solicitud de {solicitud.institucion} aprobada. Usuario habilitado: {usuario.username}.",
        )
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