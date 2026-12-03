"""Piezas compartidas por las vistas del sitio (permisos, guardado seguro y filtros)."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import IntegrityError, transaction


class SoloAdministradorMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Solo el administrador (superusuario) puede usar la vista; se controla en el servidor."""

    def test_func(self):
        return self.request.user.is_superuser


class GuardadoSeguroMixin:
    """Guarda dentro de una transacción y vuelve a mostrar el formulario si hay un conflicto."""

    mensaje_guardado = "Cambios guardados."

    def form_valid(self, form):
        try:
            with transaction.atomic():
                response = super().form_valid(form)
        except IntegrityError:
            form.add_error(
                None,
                "No se pudo guardar: otro registro usa esos datos o cambió una relación. Revisá e intentá de nuevo.",
            )
            return self.form_invalid(form)
        messages.success(self.request, self.mensaje_guardado)
        return response


class ConservarFiltrosMixin:
    """Entrega `querystring` (los filtros sin `page`) para que la paginación no los pierda."""

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        parametros = self.request.GET.copy()
        parametros.pop("page", None)
        contexto["querystring"] = parametros.urlencode()
        return contexto
