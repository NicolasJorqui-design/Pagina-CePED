from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from .forms import SolicitudAfiliacionForm
from .models import PerfilAfiliado

def solicitar_afiliacion(request):
    if request.method == 'POST':
        form = SolicitudAfiliacionForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, '¡Tu solicitud ha sido enviada con éxito! La comisión analizará tus datos.')
            return redirect('inicio')
    else:
        form = SolicitudAfiliacionForm()

    # Asegúrate de que la ruta aquí sea 'afiliacion/solicitar.html'
    return render(request, 'afiliacion/solicitar.html', {'form': form})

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
    return render(request, "afiliacion/panel_afiliado.html", {"perfil": perfil})