from django.urls import path
from . import views

urlpatterns = [
    path("cuota/", views.pagar_cuota, name="pagar_cuota"),
    path("resultado/", views.resultado_pago, name="resultado_pago"),
]