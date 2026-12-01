from django import forms
from .models import Noticia

class NoticiaForm(forms.ModelForm):
    class Meta:
        model = Noticia
        fields = ["titulo", "tipo", "fecha_evento", "resumen", "contenido", "imagen"]
        widgets = {
            "titulo": forms.TextInput(attrs={"class": "novedades-input form-control"}),
            "tipo": forms.Select(attrs={"class": "novedades-input form-select"}),
            "fecha_evento": forms.DateInput(
                attrs={"class": "novedades-input form-control", "type": "date"}
            ),
            "resumen": forms.Textarea(
                attrs={"class": "novedades-input form-control", "rows": 2}
            ),
            "contenido": forms.Textarea(
                attrs={"class": "novedades-input form-control", "rows": 6}
            ),
            "imagen": forms.ClearableFileInput(
                attrs={"class": "novedades-input form-control"}
            ),
        }