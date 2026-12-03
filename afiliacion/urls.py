from django.urls import path
from . import views

urlpatterns = [
    path('solicitar/', views.solicitar_afiliacion, name='solicitar_afiliacion'),
    path("login/", views.login_afiliado, name="login_afiliado"),
    path("logout/", views.logout_afiliado, name="logout_afiliado"),
    path("panel/", views.panel_afiliado, name="panel_afiliado"),
    path("solicitudes/", views.gestion_solicitudes, name="gestion_solicitudes"),
    path("solicitudes/<int:pk>/aprobar/", views.aprobar_solicitud, name="aprobar_solicitud"),
    path("solicitudes/<int:pk>/rechazar/", views.rechazar_solicitud, name="rechazar_solicitud"),
]