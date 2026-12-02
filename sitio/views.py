from django.views.generic import ListView, TemplateView

from afiliacion.forms import ConsultaForm
from novedades.models import Noticia
from .models import PreguntaFrecuente, Servicio


class InicioView(TemplateView):
    """HU01: misión, visión, accesos rápidos y últimas novedades."""

    template_name = "sitio/inicio.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["servicios"] = Servicio.objects.filter(activo=True)[:3]
        contexto["novedades"] = Noticia.objects.filter(publicada=True)[:3]
        return contexto


class QuienesSomosView(TemplateView):
    """HU02: historia, objeto y estructura de CePED."""

    template_name = "sitio/quienes_somos.html"


class ServiciosView(ListView):
    """HU03: servicios y beneficios para los asociados."""

    template_name = "sitio/servicios.html"
    context_object_name = "servicios"

    def get_queryset(self):
        return Servicio.objects.filter(activo=True)


class ContactoView(TemplateView):
    """HU06: preguntas frecuentes, datos de contacto y formulario de consultas."""

    template_name = "sitio/contacto.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["preguntas"] = PreguntaFrecuente.objects.filter(activa=True)
        contexto["form"] = ConsultaForm()
        return contexto
