from django import forms

from .models import SolicitudAfiliacion


class _LimpiezaMixin:
    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean(self):
        datos = super().clean()
        for campo, valor in list(datos.items()):
            if isinstance(valor, str):
                datos[campo] = valor.strip()
        return datos


class SolicitudForm(_LimpiezaMixin, forms.ModelForm):
    """Solicitud de afiliación (HU05): todos los datos de la institución son obligatorios."""

    class Meta:
        model = SolicitudAfiliacion
        fields = (
            "institucion",
            "entidad_propietaria",
            "provincia",
            "localidad",
            "email",
            "telefono",
            "responsable_contacto",
            "mensaje",
        )
        labels = {"mensaje": "Comentarios (opcional)"}
        widgets = {"mensaje": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in ("entidad_propietaria", "provincia", "localidad", "telefono"):
            self.fields[campo].required = True
        self.instance.motivo = SolicitudAfiliacion.Motivo.ASOCIAR


class ConsultaForm(_LimpiezaMixin, forms.ModelForm):
    """Consulta general (HU06): solo pide lo necesario para poder responder."""

    class Meta:
        model = SolicitudAfiliacion
        fields = ("institucion", "responsable_contacto", "email", "telefono", "mensaje")
        labels = {
            "institucion": "Institución u organización",
            "responsable_contacto": "Tu nombre y cargo",
            "telefono": "Teléfono (opcional)",
            "mensaje": "Tu consulta",
        }
        widgets = {"mensaje": forms.Textarea(attrs={"rows": 5})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["mensaje"].required = True
        self.instance.motivo = SolicitudAfiliacion.Motivo.CONSULTA
