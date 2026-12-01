from django.urls import path
from . import views

urlpatterns = [
    path('solicitar/', views.solicitar_afiliacion, name='solicitar_afiliacion'),
    path("login/", views.login_afiliado, name="login_afiliado"),
    path("logout/", views.logout_afiliado, name="logout_afiliado"),
    path("panel/", views.panel_afiliado, name="panel_afiliado"),
]