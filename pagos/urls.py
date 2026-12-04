from django.urls import path
from . import views

urlpatterns = [
    path("cuota/", views.pagar_cuota, name="pagar_cuota"),
    path("resultado/", views.resultado_pago, name="resultado_pago"),
    path("mis-cuotas/", views.mis_cuotas, name="mis_cuotas"),
    path("cuota/<int:pk>/actualizar/", views.actualizar_estado_cuota, name="actualizar_estado_cuota"),
    path("gestion/", views.gestion_cuotas, name="gestion_cuotas"),
    path("gestion/<int:pk>/anular/", views.anular_cuota, name="anular_cuota"),
]