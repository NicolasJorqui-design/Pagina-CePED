from django.urls import path
from . import views

app_name = "afiliacion"
urlpatterns = [
    path("", views.SolicitudCreateView.as_view(), name="solicitar"),
    path("consulta/", views.ConsultaCreateView.as_view(), name="consulta"),
    path("recibidas/", views.SolicitudListView.as_view(), name="lista"),
    path("recibidas/<int:pk>/", views.SolicitudDetailView.as_view(), name="detalle"),
    path("recibidas/<int:pk>/estado/", views.cambiar_estado, name="estado"),
]
