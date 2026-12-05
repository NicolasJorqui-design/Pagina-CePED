import re

from django import forms
from .models import PerfilAfiliado, SolicitudAfiliacion


def _solo_digitos(texto):
    return re.sub(r"\D", "", texto or "")


class SolicitudAfiliacionForm(forms.ModelForm):
    class Meta:
        model = SolicitudAfiliacion
        fields = [
            "institucion",
            "cuit",
            "entidad_propietaria",
            "provincia",
            "localidad",
            "email",
            "telefono",
            "responsable_contacto",
            "motivo",
            "documentacion",
            "imagen",
            "mensaje",
        ]
        widgets = {
            "institucion": forms.TextInput(
                attrs={
                    "class": "form-control afiliacion-input",
                    "placeholder": "Nombre de la institución",
                }
            ),
            "cuit": forms.TextInput(
                attrs={
                    "class": "form-control afiliacion-input",
                    "placeholder": "Ej: 30-12345678-9",
                }
            ),
            "entidad_propietaria": forms.TextInput(
                attrs={
                    "class": "form-control afiliacion-input",
                    "placeholder": "Entidad propietaria",
                }
            ),
            "provincia": forms.TextInput(
                attrs={"class": "form-control afiliacion-input"}
            ),
            "localidad": forms.TextInput(
                attrs={"class": "form-control afiliacion-input"}
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control afiliacion-input",
                    "placeholder": "ejemplo@correo.com",
                }
            ),
            "telefono": forms.TextInput(
                attrs={"class": "form-control afiliacion-input"}
            ),
            "responsable_contacto": forms.TextInput(
                attrs={
                    "class": "form-control afiliacion-input",
                    "placeholder": "Nombre, Apellido y Cargo",
                }
            ),
            "motivo": forms.Select(
                attrs={"class": "form-select afiliacion-input"}
            ),
            "documentacion": forms.ClearableFileInput(
                attrs={
                    "class": "form-control afiliacion-input",
                    "accept": ".pdf,.doc,.docx",
                }
            ),
            "imagen": forms.ClearableFileInput(
                attrs={
                    "class": "form-control afiliacion-input",
                    "accept": "image/*",
                }
            ),
            "mensaje": forms.Textarea(
                attrs={"class": "form-control afiliacion-input", "rows": 4}
            ),
        }

    def clean(self):
        datos = super().clean()
        if datos.get("motivo") != "ASOCIAR":
            return datos

        vigentes = SolicitudAfiliacion.objects.filter(estado__in=["pendiente", "aprobada"], motivo="ASOCIAR")
        cuit = _solo_digitos(datos.get("cuit"))
        if cuit:
            repetido = any(_solo_digitos(c) == cuit for c in vigentes.values_list("cuit", flat=True))
            ya_afiliada = any(_solo_digitos(c) == cuit for c in PerfilAfiliado.objects.values_list("cuit", flat=True))
            if repetido or ya_afiliada:
                self.add_error("cuit", "Ya hay una solicitud o una institución afiliada con ese CUIT.")

        email = (datos.get("email") or "").strip()
        if email and vigentes.filter(email__iexact=email).exists():
            self.add_error("email", "Ya hay una solicitud de afiliación con ese correo electrónico.")
        return datos
