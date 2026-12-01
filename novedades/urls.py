from django.urls import path
from . import views

urlpatterns = [
    path("", views.lista_noticias, name="lista_noticias"),
    path("<int:pk>/", views.detalle_noticia, name="detalle_noticia"),
    path("admin-login/", views.login_admin, name="login_admin"),
    path("admin-logout/", views.logout_admin, name="logout_admin"),
    path("gestion/", views.panel_novedades, name="panel_novedades"),
    path("gestion/nueva/", views.crear_publicacion, name="crear_publicacion"),
    path("gestion/editar/<int:pk>/", views.editar_publicacion, name="editar_publicacion"),
    path("gestion/eliminar/<int:pk>/", views.eliminar_publicacion, name="eliminar_publicacion"),
]