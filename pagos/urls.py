from django.urls import path
from . import views

urlpatterns = [
    path("cuota/", views.pagar_cuota, name="pagar_cuota"),
    path("resultado/", views.resultado_pago, name="resultado_pago"),
    path("mis-cuotas/", views.mis_cuotas, name="mis_cuotas"),
    path("gestion/", views.gestion_cuotas, name="gestion_cuotas"),
]