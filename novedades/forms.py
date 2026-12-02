from django import forms
from .models import Noticia


class NoticiaForm(forms.ModelForm):
    class Meta:
        model = Noticia
        fields = (
            "titulo",
            "tipo",
            "resumen",
            "contenido",
            "fecha_publicacion",
            "fecha_evento",
            "publicada",
        )
        widgets = {
            "contenido": forms.Textarea(attrs={"rows": 8}),
            "fecha_publicacion": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "fecha_evento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def clean_titulo(self):
        return self.cleaned_data["titulo"].strip()

    def clean(self):
        datos = super().clean()
        tipo = datos.get("tipo")
        if tipo == Noticia.Tipo.EVENTO and not datos.get("fecha_evento"):
            self.add_error("fecha_evento", "Indicá el día en que se realiza el evento.")
        if tipo == Noticia.Tipo.NOTICIA:
            datos["fecha_evento"] = None
        return datos
