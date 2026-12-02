from django.urls import path
from . import views

app_name = "sitio"
urlpatterns = [
    path("", views.InicioView.as_view(), name="inicio"),
    path("quienes-somos/", views.QuienesSomosView.as_view(), name="quienes_somos"),
    path("servicios/", views.ServiciosView.as_view(), name="servicios"),
    path("contacto/", views.ContactoView.as_view(), name="contacto"),
]
