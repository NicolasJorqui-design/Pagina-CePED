from django.conf import settings
from django.shortcuts import render

from novedades.models import Noticia

from .models import PreguntaFrecuente, Servicio


def inicio(request):
    # Las 3 últimas noticias/eventos publicados
    ultimas_noticias = Noticia.objects.all()[:3]
    return render(request, 'core/inicio.html', {'ultimas_noticias': ultimas_noticias})


def quienes_somos(request):
    return render(request, 'core/quienes_somos.html')


def preguntas_frecuentes(request):
    preguntas = PreguntaFrecuente.objects.filter(activa=True)
    return render(request, 'core/preguntas_frecuentes.html', {'preguntas': preguntas})


def servicios(request):
    return render(request, 'core/servicios.html', {'servicios': Servicio.objects.filter(activo=True)})


def contacto(request):
    contexto = {
        'email': settings.CONTACT_EMAIL,
        'direccion': settings.SITE_DIRECCION,
        'telefono': settings.SITE_TELEFONO,
    }
    return render(request, 'core/contacto.html', contexto)
