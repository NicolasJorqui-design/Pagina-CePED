from django import forms
from .models import SolicitudAfiliacion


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