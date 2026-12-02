from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from inicio.mixins import ConservarFiltrosMixin, GuardadoSeguroMixin, SoloAdministradorMixin
from .forms import NoticiaForm
from .models import Noticia


class NovedadesListView(ConservarFiltrosMixin, ListView):
    """Listado público, de la más nueva a la más antigua, con filtro por tipo."""

    template_name = "novedades/lista.html"
    context_object_name = "novedades"
    paginate_by = 9

    def tipo_elegido(self):
        tipo = self.request.GET.get("tipo", "")
        return tipo if tipo in Noticia.Tipo.values else ""

    def get_queryset(self):
        consulta = Noticia.objects.filter(publicada=True)
        tipo = self.tipo_elegido()
        return consulta.filter(tipo=tipo) if tipo else consulta

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["tipo_actual"] = self.tipo_elegido()
        contexto["tipos"] = Noticia.Tipo.choices
        return contexto


class NovedadDetailView(DetailView):
    template_name = "novedades/detalle.html"

    def get_queryset(self):
        return Noticia.objects.filter(publicada=True)


class GestionListView(LoginRequiredMixin, ConservarFiltrosMixin, ListView):
    """Listado interno: incluye las no publicadas."""

    model = Noticia
    template_name = "novedades/gestion_lista.html"
    paginate_by = 15


class NoticiaCreateView(LoginRequiredMixin, GuardadoSeguroMixin, CreateView):
    model = Noticia
    form_class = NoticiaForm
    template_name = "novedades/formulario.html"
    success_url = reverse_lazy("novedades:gestion")

    def form_valid(self, form):
        form.instance.creado_por = self.request.user
        form.instance.actualizado_por = self.request.user
        return super().form_valid(form)


class NoticiaUpdateView(LoginRequiredMixin, GuardadoSeguroMixin, UpdateView):
    model = Noticia
    form_class = NoticiaForm
    template_name = "novedades/formulario.html"
    success_url = reverse_lazy("novedades:gestion")

    def form_valid(self, form):
        form.instance.actualizado_por = self.request.user
        return super().form_valid(form)


class NoticiaDeleteView(SoloAdministradorMixin, DeleteView):
    model = Noticia
    template_name = "novedades/confirmar_baja.html"
    success_url = reverse_lazy("novedades:gestion")

    def form_valid(self, form):
        messages.success(self.request, "Publicación eliminada.")
        return super().form_valid(form)
