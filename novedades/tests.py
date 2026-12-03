import datetime

from django.test import TestCase
from django.urls import reverse

from cuentas.models import Usuario
from inicio.testing import entorno_de_pruebas
from novedades.models import Noticia

DATOS = {"titulo": "Nueva noticia", "tipo": "noticia", "resumen": "Resumen", "contenido": "Contenido completo"}


@entorno_de_pruebas
class NovedadesPublicasTests(TestCase):
    def setUp(self):
        self.noticia = Noticia.objects.create(titulo="Noticia 1", tipo="noticia", resumen="r", contenido="c")
        self.evento = Noticia.objects.create(
            titulo="Evento 1", tipo="evento", resumen="r", contenido="c",
            fecha_evento=datetime.date(2027, 3, 1),
        )

    def test_listado_muestra_noticias_y_eventos(self):
        respuesta = self.client.get(reverse("lista_noticias"))
        self.assertContains(respuesta, "Noticia 1")
        self.assertContains(respuesta, "Evento 1")

    def test_detalle_de_una_publicacion(self):
        self.assertContains(self.client.get(reverse("detalle_noticia", args=[self.noticia.pk])), "Noticia 1")

    def test_detalle_inexistente_da_404(self):
        self.assertEqual(self.client.get(reverse("detalle_noticia", args=[9999])).status_code, 404)

    def test_la_gestion_requiere_administrador(self):
        respuesta = self.client.get(reverse("panel_novedades"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)

    def test_str_del_modelo(self):
        self.assertEqual(str(self.evento), "[Próximo Evento] Evento 1")


@entorno_de_pruebas
class NovedadesGestionTests(TestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_superuser("admin", "admin@ceped.org.ar", "Clave-segura-123")
        self.client.force_login(self.admin)

    def test_crear_publicacion(self):
        respuesta = self.client.post(reverse("crear_publicacion"), DATOS)
        self.assertRedirects(respuesta, reverse("panel_novedades"))
        self.assertTrue(Noticia.objects.filter(titulo="Nueva noticia").exists())

    def test_crear_publicacion_incompleta_no_guarda(self):
        respuesta = self.client.post(reverse("crear_publicacion"), {**DATOS, "titulo": ""})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Noticia.objects.count(), 0)

    def test_editar_publicacion(self):
        n = Noticia.objects.create(**DATOS)
        self.client.post(reverse("editar_publicacion", args=[n.pk]), {**DATOS, "titulo": "Título nuevo"})
        n.refresh_from_db()
        self.assertEqual(n.titulo, "Título nuevo")

    def test_eliminar_publicacion(self):
        n = Noticia.objects.create(**DATOS)
        self.client.post(reverse("eliminar_publicacion", args=[n.pk]))
        self.assertFalse(Noticia.objects.filter(pk=n.pk).exists())

    def test_usuario_sin_permisos_no_gestiona(self):
        comun = Usuario.objects.create_user("comun", "c@x.org", "Clave-segura-123", is_active=True, estado="aprobado")
        self.client.force_login(comun)
        self.assertEqual(self.client.get(reverse("panel_novedades")).status_code, 403)


@entorno_de_pruebas
class FiltroPorTipoTests(TestCase):
    def setUp(self):
        Noticia.objects.create(titulo="Solo noticia", tipo="noticia", resumen="r", contenido="c")
        Noticia.objects.create(titulo="Solo evento", tipo="evento", resumen="r", contenido="c")

    def test_sin_filtro_muestra_todo(self):
        respuesta = self.client.get(reverse("lista_noticias"))
        self.assertContains(respuesta, "Solo noticia")
        self.assertContains(respuesta, "Solo evento")

    def test_filtra_solo_eventos(self):
        respuesta = self.client.get(reverse("lista_noticias"), {"tipo": "evento"})
        self.assertContains(respuesta, "Solo evento")
        self.assertNotContains(respuesta, "Solo noticia")

    def test_filtra_solo_noticias(self):
        respuesta = self.client.get(reverse("lista_noticias"), {"tipo": "noticia"})
        self.assertContains(respuesta, "Solo noticia")
        self.assertNotContains(respuesta, "Solo evento")

    def test_tipo_invalido_se_ignora(self):
        respuesta = self.client.get(reverse("lista_noticias"), {"tipo": "cualquiera"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Solo noticia")
