import datetime

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from inicio.testing import entorno_de_pruebas
from cuentas.models import Usuario
from .models import Noticia


def crear(usuario, **extra):
    datos = dict(
        titulo="Titulo",
        tipo="noticia",
        resumen="Resumen",
        contenido="Contenido de la publicación.",
        creado_por=usuario,
        actualizado_por=usuario,
    )
    datos.update(extra)
    return Noticia.objects.create(**datos)


@entorno_de_pruebas
class BaseTestCase(TestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_superuser("admin", "admin@ceped.org.ar", "Clave-segura-123")
        self.operador = Usuario.objects.create_user(
            "operador", "op@ceped.org.ar", "Clave-segura-123", is_active=True, estado="aprobado"
        )


class ListadoPublicoTests(BaseTestCase):
    def test_muestra_solo_publicadas_de_la_mas_nueva_a_la_mas_antigua(self):
        hoy = timezone.localdate()
        crear(self.admin, titulo="Vieja", fecha_publicacion=hoy - datetime.timedelta(days=5))
        crear(self.admin, titulo="Nueva", fecha_publicacion=hoy)
        crear(self.admin, titulo="Oculta", publicada=False)
        respuesta = self.client.get(reverse("novedades:lista"))
        contenido = respuesta.content.decode()
        self.assertNotContains(respuesta, "Oculta")
        self.assertLess(contenido.index("Nueva"), contenido.index("Vieja"))

    def test_filtra_por_tipo(self):
        crear(self.admin, titulo="Una noticia")
        crear(self.admin, titulo="Un evento", tipo="evento", fecha_evento=timezone.localdate())
        respuesta = self.client.get(reverse("novedades:lista"), {"tipo": "evento"})
        self.assertContains(respuesta, "Un evento")
        self.assertNotContains(respuesta, "Una noticia")

    def test_un_tipo_invalido_se_ignora(self):
        crear(self.admin, titulo="Una noticia")
        respuesta = self.client.get(reverse("novedades:lista"), {"tipo": "otra-cosa"})
        self.assertContains(respuesta, "Una noticia")

    def test_la_paginacion_conserva_el_filtro(self):
        for i in range(10):
            crear(self.admin, titulo=f"Evento {i}", tipo="evento", fecha_evento=timezone.localdate())
        respuesta = self.client.get(reverse("novedades:lista"), {"tipo": "evento"})
        self.assertContains(respuesta, "?tipo=evento&page=2")

    def test_sin_publicaciones_muestra_un_mensaje(self):
        self.assertContains(self.client.get(reverse("novedades:lista")), "Todavía no hay publicaciones")


class DetalleTests(BaseTestCase):
    def test_muestra_el_detalle_con_la_fecha_del_evento(self):
        n = crear(self.admin, titulo="Congreso", tipo="evento", fecha_evento=datetime.date(2027, 3, 15))
        respuesta = self.client.get(reverse("novedades:detalle", args=[n.pk]))
        self.assertContains(respuesta, "Congreso")
        self.assertContains(respuesta, "15/03/2027")

    def test_una_publicacion_oculta_da_404(self):
        n = crear(self.admin, publicada=False)
        self.assertEqual(self.client.get(reverse("novedades:detalle", args=[n.pk])).status_code, 404)

    def test_el_contenido_no_ejecuta_html(self):
        n = crear(self.admin, contenido="<script>alert(1)</script>")
        self.assertNotContains(self.client.get(reverse("novedades:detalle", args=[n.pk])), "<script>alert(1)")


class GestionTests(BaseTestCase):
    datos = {
        "titulo": "  Nueva publicación ",
        "tipo": "noticia",
        "resumen": "Un resumen",
        "contenido": "El contenido",
        "fecha_publicacion": "2026-11-01",
        "publicada": "on",
    }

    def test_la_gestion_requiere_iniciar_sesion(self):
        for nombre in ("novedades:gestion", "novedades:crear"):
            respuesta = self.client.get(reverse(nombre))
            self.assertEqual(respuesta.status_code, 302)
            self.assertIn(reverse("cuentas:login"), respuesta.url)

    def test_un_operador_crea_una_noticia(self):
        self.client.force_login(self.operador)
        respuesta = self.client.post(reverse("novedades:crear"), self.datos)
        self.assertRedirects(respuesta, reverse("novedades:gestion"))
        n = Noticia.objects.get()
        self.assertEqual(n.titulo, "Nueva publicación")
        self.assertEqual(n.creado_por, self.operador)

    def test_un_evento_necesita_fecha(self):
        self.client.force_login(self.operador)
        respuesta = self.client.post(reverse("novedades:crear"), {**self.datos, "tipo": "evento"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Indicá el día en que se realiza el evento")
        self.assertEqual(Noticia.objects.count(), 0)

    def test_una_noticia_descarta_la_fecha_de_evento(self):
        self.client.force_login(self.operador)
        self.client.post(reverse("novedades:crear"), {**self.datos, "fecha_evento": "2026-12-01"})
        self.assertIsNone(Noticia.objects.get().fecha_evento)

    def test_editar_registra_quien_actualizo(self):
        n = crear(self.admin)
        self.client.force_login(self.operador)
        self.client.post(reverse("novedades:editar", args=[n.pk]), {**self.datos, "titulo": "Cambiado"})
        n.refresh_from_db()
        self.assertEqual(n.titulo, "Cambiado")
        self.assertEqual(n.actualizado_por, self.operador)
        self.assertEqual(n.creado_por, self.admin)

    def test_la_gestion_incluye_las_ocultas(self):
        crear(self.admin, titulo="Oculta", publicada=False)
        self.client.force_login(self.operador)
        self.assertContains(self.client.get(reverse("novedades:gestion")), "Oculta")

    def test_un_operador_no_puede_eliminar(self):
        n = crear(self.admin)
        self.client.force_login(self.operador)
        self.assertEqual(self.client.post(reverse("novedades:eliminar", args=[n.pk])).status_code, 403)
        self.assertTrue(Noticia.objects.filter(pk=n.pk).exists())

    def test_el_administrador_elimina(self):
        n = crear(self.admin)
        self.client.force_login(self.admin)
        self.client.post(reverse("novedades:eliminar", args=[n.pk]))
        self.assertFalse(Noticia.objects.filter(pk=n.pk).exists())


class RestriccionTests(BaseTestCase):
    def test_la_base_rechaza_un_evento_sin_fecha(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            crear(self.admin, tipo="evento", fecha_evento=None)
