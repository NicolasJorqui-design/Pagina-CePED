from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView

from inicio.mixins import ConservarFiltrosMixin
from .forms import ConsultaForm, SolicitudForm
from .models import SolicitudAfiliacion
from .services import enviar_aviso


class SolicitudCreateView(CreateView):
    """Formulario público: guarda la solicitud, avisa por correo y muestra un mensaje de éxito."""

    model = SolicitudAfiliacion
    form_class = SolicitudForm
    template_name = "afiliacion/solicitar.html"
    success_url = reverse_lazy("afiliacion:solicitar")
    mensaje_exito = "Recibimos tu solicitud. La Secretaría se va a comunicar con vos al correo informado."

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
        enviar_aviso(self.object)
        messages.success(self.request, self.mensaje_exito)
        return response


class ConsultaCreateView(SolicitudCreateView):
    """Recibe el formulario de consultas de la página de contacto."""

    form_class = ConsultaForm
    template_name = "afiliacion/consulta.html"
    success_url = reverse_lazy("sitio:contacto")
    mensaje_exito = "Recibimos tu consulta. Te vamos a responder al correo informado."


class SolicitudListView(LoginRequiredMixin, ConservarFiltrosMixin, ListView):
    """Listado interno de lo recibido, con filtros por estado y por motivo."""

    model = SolicitudAfiliacion
    template_name = "afiliacion/lista.html"
    context_object_name = "solicitudes"
    paginate_by = 15

    def get_queryset(self):
        consulta = SolicitudAfiliacion.objects.select_related("atendida_por")
        estado = self.request.GET.get("estado", "")
        if estado == "pendientes":
            consulta = consulta.filter(atendida=False)
        elif estado == "atendidas":
            consulta = consulta.filter(atendida=True)
        motivo = self.request.GET.get("motivo", "")
        if motivo in SolicitudAfiliacion.Motivo.values:
            consulta = consulta.filter(motivo=motivo)
        return consulta

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["estado_actual"] = self.request.GET.get("estado", "")
        contexto["motivo_actual"] = self.request.GET.get("motivo", "")
        contexto["motivos"] = SolicitudAfiliacion.Motivo.choices
        return contexto


class SolicitudDetailView(LoginRequiredMixin, DetailView):
    model = SolicitudAfiliacion
    template_name = "afiliacion/detalle.html"


@login_required
@require_POST
def cambiar_estado(request, pk):
    solicitud = get_object_or_404(SolicitudAfiliacion, pk=pk)
    with transaction.atomic():
        if request.POST.get("accion") == "reabrir":
            solicitud.reabrir()
            messages.success(request, "La solicitud volvió a pendientes.")
        else:
            solicitud.marcar_atendida(request.user)
            messages.success(request, "La solicitud quedó marcada como atendida.")
    return redirect("afiliacion:detalle", pk=pk)
