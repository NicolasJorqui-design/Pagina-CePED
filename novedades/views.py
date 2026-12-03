from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import get_object_or_404, redirect, render
from cuentas.decorators import redirigir_al_ingreso_unico, solo_personal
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
    """Ruta histórica: el ingreso es único (cuentas:login)."""
    return redirigir_al_ingreso_unico(request)

def logout_admin(request):
    logout(request)
    messages.info(request, "Sesión administrativa cerrada.")
    return redirect("cuentas:login")

@solo_personal
def panel_novedades(request):
    publicaciones = Noticia.objects.all()
    return render(request, "novedades/panel_novedades.html", {"publicaciones": publicaciones})

@solo_personal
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

@solo_personal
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

@solo_personal
def eliminar_publicacion(request, pk):
    publicacion = get_object_or_404(Noticia, pk=pk)
    if request.method == "POST":
        publicacion.delete()
        messages.success(request, "Publicación eliminada.")
    return redirect("panel_novedades")