from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from io import StringIO

from inicio.testing import entorno_de_pruebas
from afiliacion.models import PerfilAfiliado, SolicitudAfiliacion
from core.models import PreguntaFrecuente, Servicio
from pagos.models import PagoCuota
from cuentas.models import Usuario
from novedades.models import Noticia


@entorno_de_pruebas
class PanelTests(TestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_superuser("admin", "admin@ceped.org.ar", "Clave-segura-123")
        self.operador = Usuario.objects.create_user(
            "operador", "op@ceped.org.ar", "Clave-segura-123", is_active=True, estado="aprobado"
        )

    def test_el_panel_requiere_iniciar_sesion(self):
        respuesta = self.client.get(reverse("inicio:home"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)

    def test_el_panel_cuenta_lo_pendiente(self):
        SolicitudAfiliacion.objects.create(
            institucion="Pendiente SA", entidad_propietaria="X", provincia="Salta", localidad="Salta",
            email="a@b.org", telefono="3874000000", responsable_contacto="Ana",
        )
        self.client.force_login(self.operador)
        respuesta = self.client.get(reverse("inicio:home"))
        self.assertContains(respuesta, "Pendiente SA")
        self.assertEqual(respuesta.context["solicitudes_pendientes"], 1)
        self.assertIsNone(respuesta.context["accesos_pendientes"])

    def test_el_administrador_ve_los_accesos_pendientes(self):
        Usuario.objects.create_user("nuevo", "n@x.org", "Clave-segura-123")  # queda pendiente de aprobación
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("inicio:home")).context["accesos_pendientes"], 1)

    def test_la_comprobacion_de_salud_responde(self):
        respuesta = self.client.get(reverse("inicio:salud"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json(), {"estado": "ok"})


@entorno_de_pruebas
class DatosDeEjemploTests(TestCase):
    def test_cargar_demo_agrega_sin_duplicar(self):
        call_command("cargar_demo", stdout=StringIO())
        cantidad = (Noticia.objects.count(), SolicitudAfiliacion.objects.count(), PagoCuota.objects.count(), PreguntaFrecuente.objects.count(), Servicio.objects.count())
        self.assertGreaterEqual(Noticia.objects.filter(tipo="evento").count(), 5)
        self.assertGreaterEqual(Noticia.objects.filter(tipo="noticia").count(), 6)
        congreso = Noticia.objects.get(titulo="Congreso Internacional de Educación a Distancia")
        self.assertEqual(congreso.tipo, "noticia")
        self.assertIsNone(congreso.fecha_evento)
        self.assertGreaterEqual(SolicitudAfiliacion.objects.count(), 10)
        self.assertGreaterEqual(PerfilAfiliado.objects.count(), 10)
        self.assertGreaterEqual(PagoCuota.objects.count(), 10)
        self.assertGreaterEqual(PreguntaFrecuente.objects.count(), 10)
        self.assertGreaterEqual(Servicio.objects.count(), 10)
        call_command("cargar_demo", stdout=StringIO())
        self.assertEqual(
            (Noticia.objects.count(), SolicitudAfiliacion.objects.count(), PagoCuota.objects.count(), PreguntaFrecuente.objects.count(), Servicio.objects.count()), cantidad
        )


@entorno_de_pruebas
class MigracionesTests(TestCase):
    def test_no_hay_cambios_de_modelo_sin_migrar(self):
        call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())
