from django.urls import path
from . import views

app_name = "novedades"
urlpatterns = [
    path("", views.NovedadesListView.as_view(), name="lista"),
    path("<int:pk>/", views.NovedadDetailView.as_view(), name="detalle"),
    path("gestion/", views.GestionListView.as_view(), name="gestion"),
    path("gestion/nueva/", views.NoticiaCreateView.as_view(), name="crear"),
    path("gestion/<int:pk>/editar/", views.NoticiaUpdateView.as_view(), name="editar"),
    path("gestion/<int:pk>/eliminar/", views.NoticiaDeleteView.as_view(), name="eliminar"),
]
