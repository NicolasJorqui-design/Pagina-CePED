from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
from .forms import NoticiaForm
from .models import Noticia

def lista_noticias(request):
    tipo = request.GET.get("tipo", "")
    noticias = Noticia.objects.all()
    if tipo in dict(Noticia.TIPOS):
        noticias = noticias.filter(tipo=tipo)
    else:
        tipo = ""
    return render(
        request,
        'novedades/lista_noticias.html',
        {'noticias': noticias, 'tipo_filtro': tipo, 'tipos': Noticia.TIPOS},
    )

def detalle_noticia(request, pk):
    noticia = get_object_or_404(Noticia, pk=pk)
    return render(request, 'novedades/detalle_noticia.html', {'noticia': noticia})

def es_administrador(user):
    return user.is_authenticated and user.is_staff

def login_admin(request):
    if es_administrador(request.user):
        return redirect("panel_novedades")

    if request.method == "POST":
        usuario = request.POST.get("usuario", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=usuario, password=password)

        if user is not None and user.is_staff:
            login(request, user)
            messages.success(request, "Bienvenido al panel de administración de CePED.")
            return redirect("panel_novedades")

        messages.error(request, "Credenciales inválidas o usuario sin permisos de administrador.")

    return render(request, "novedades/login_admin.html")

def logout_admin(request):
    logout(request)
    messages.info(request, "Sesión administrativa cerrada.")
    return redirect("login_admin")

@user_passes_test(es_administrador, login_url="login_admin")
def panel_novedades(request):
    publicaciones = Noticia.objects.all()
    return render(request, "novedades/panel_novedades.html", {"publicaciones": publicaciones})

@user_passes_test(es_administrador, login_url="login_admin")
def crear_publicacion(request):
    if request.method == "POST":
        form = NoticiaForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Publicación creada correctamente.")
            return redirect("panel_novedades")
    else:
        form = NoticiaForm()

    return render(
        request,
        "novedades/form_publicacion.html",
        {"form": form, "accion": "Nueva Noticia o Evento"},
    )

@user_passes_test(es_administrador, login_url="login_admin")
def editar_publicacion(request, pk):
    publicacion = get_object_or_404(Noticia, pk=pk)

    if request.method == "POST":
        form = NoticiaForm(request.POST, request.FILES, instance=publicacion)
        if form.is_valid():
            form.save()
            messages.success(request, "Publicación actualizada.")
            return redirect("panel_novedades")
    else:
        form = NoticiaForm(instance=publicacion)

    return render(
        request,
        "novedades/form_publicacion.html",
        {"form": form, "accion": "Editar Publicación"},
    )

@user_passes_test(es_administrador, login_url="login_admin")
def eliminar_publicacion(request, pk):
    publicacion = get_object_or_404(Noticia, pk=pk)
    if request.method == "POST":
        publicacion.delete()
        messages.success(request, "Publicación eliminada.")
    return redirect("panel_novedades")