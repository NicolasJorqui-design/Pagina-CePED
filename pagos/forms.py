from datetime import date
from django import forms
from .models import PagoCuota


class PagoCuotaForm(forms.ModelForm):
    class Meta:
        model = PagoCuota
        fields = ["mes", "anio", "monto"]
        widgets = {
            "mes": forms.Select(attrs={"class": "form-select pagos-input"}),
            "anio": forms.NumberInput(
                attrs={"class": "form-control pagos-input", "min": 2025, "max": 2100}
            ),
            "monto": forms.NumberInput(
                attrs={
                    "class": "form-control pagos-input",
                    "step": "0.01",
                    "min": "1.00",
                }
            ),
        }

    def __init__(self, *args, monto_defecto="15000.00", **kwargs):
        super().__init__(*args, **kwargs)
        hoy = date.today()
        if not self.is_bound:
            self.fields["mes"].initial = hoy.month
            self.fields["anio"].initial = hoy.year
            self.fields["monto"].initial = monto_defecto