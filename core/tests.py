from django.test import TestCase, override_settings
from django.urls import reverse

from afiliacion.models import PerfilAfiliado
from cuentas.models import Usuario
from core.models import PreguntaFrecuente, Servicio
from inicio.testing import entorno_de_pruebas


@entorno_de_pruebas
class PaginasPublicasTests(TestCase):
    def test_paginas_publicas_responden(self):
        for nombre in ("inicio", "quienes_somos", "preguntas_frecuentes", "servicios", "contacto"):
            with self.subTest(pagina=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)

    def test_pagina_inexistente_muestra_404_propio(self):
        self.assertEqual(self.client.get("/no-existe/").status_code, 404)

    def test_todas_las_paginas_llevan_el_icono_de_la_pestana(self):
        for nombre in ("inicio", "contacto", "pagar_cuota", "login_afiliado"):
            with self.subTest(pagina=nombre):
                self.assertContains(self.client.get(reverse(nombre)), "favicon.ico")

    def test_los_archivos_del_icono_existen(self):
        from django.contrib.staticfiles import finders
        for archivo in ("favicon.ico", "favicon-32.png", "apple-touch-icon.png"):
            with self.subTest(archivo=archivo):
                self.assertIsNotNone(finders.find("img/" + archivo))

    def test_la_barra_de_navegacion_enlaza_servicios_y_contacto(self):
        respuesta = self.client.get(reverse("inicio"))
        self.assertContains(respuesta, reverse("servicios"))
        self.assertContains(respuesta, reverse("contacto"))


@entorno_de_pruebas
class PreguntasFrecuentesTests(TestCase):
    def test_las_preguntas_iniciales_vienen_de_la_base(self):
        self.assertGreaterEqual(PreguntaFrecuente.objects.count(), 4)
        respuesta = self.client.get(reverse("preguntas_frecuentes"))
        self.assertContains(respuesta, "¿Qué es CePED y cuál es su objetivo principal?")
        self.assertContains(respuesta, 'id="accordionFAQ"', count=1)

    def test_una_pregunta_inactiva_no_se_muestra(self):
        PreguntaFrecuente.objects.create(pregunta="Pregunta oculta", respuesta="x", activa=False)
        self.assertNotContains(self.client.get(reverse("preguntas_frecuentes")), "Pregunta oculta")

    def test_una_pregunta_nueva_aparece_sin_tocar_el_codigo(self):
        PreguntaFrecuente.objects.create(pregunta="¿Pregunta nueva?", respuesta="Respuesta nueva", orden=99)
        self.assertContains(self.client.get(reverse("preguntas_frecuentes")), "¿Pregunta nueva?")

    def test_sin_preguntas_muestra_un_mensaje_y_no_una_pantalla_vacia(self):
        PreguntaFrecuente.objects.all().delete()
        respuesta = self.client.get(reverse("preguntas_frecuentes"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Todavía no hay preguntas cargadas")


@entorno_de_pruebas
class ServiciosTests(TestCase):
    def test_se_listan_los_servicios_activos(self):
        self.assertGreaterEqual(Servicio.objects.count(), 4)
        self.assertContains(self.client.get(reverse("servicios")), "Representación oficial")

    def test_un_servicio_inactivo_no_se_muestra(self):
        Servicio.objects.create(titulo="Servicio oculto", descripcion="x", activo=False)
        self.assertNotContains(self.client.get(reverse("servicios")), "Servicio oculto")

    def test_sin_servicios_muestra_un_mensaje(self):
        Servicio.objects.all().delete()
        self.assertContains(self.client.get(reverse("servicios")), "Todavía no hay servicios cargados")


@entorno_de_pruebas
class ContactoTests(TestCase):
    @override_settings(CONTACT_EMAIL="info@ceped.test", SITE_DIRECCION="Calle 123, Salta", SITE_TELEFONO="387 400-0000")
    def test_muestra_los_datos_de_contacto_de_la_configuracion(self):
        respuesta = self.client.get(reverse("contacto"))
        self.assertContains(respuesta, "info@ceped.test")
        self.assertContains(respuesta, "Calle 123, Salta")
        self.assertContains(respuesta, "387 400-0000")

    def test_incluye_mapa_y_mensaje_de_respaldo_sin_conexion(self):
        respuesta = self.client.get(reverse("contacto"))
        self.assertContains(respuesta, "openstreetmap.org")
        self.assertContains(respuesta, "No se pudo cargar el mapa")

    @override_settings(SITE_TELEFONO="")
    def test_sin_telefono_no_muestra_el_campo_vacio(self):
        self.assertNotContains(self.client.get(reverse("contacto")), "Teléfono:")


@entorno_de_pruebas
class QuienesSomosTests(TestCase):
    def test_muestra_el_organigrama_y_la_comision_directiva(self):
        respuesta = self.client.get(reverse("quienes_somos"))
        for texto in ("Organigrama", "Asamblea General", "Revisora de Cuentas", "Junta Electoral", "Comisión Directiva"):
            with self.subTest(texto=texto):
                self.assertContains(respuesta, texto)

    def test_sin_instituciones_muestra_un_mensaje(self):
        self.assertContains(self.client.get(reverse("quienes_somos")), "Todavía no hay instituciones asociadas")

    def test_lista_solo_las_instituciones_activas(self):
        casos = (("Instituto Activo", "activo"), ("Instituto Suspendido", "suspendido"), ("Instituto Pendiente", "pendiente"))
        for n, (nombre, estado) in enumerate(casos):
            usuario = Usuario.objects.create_user(f"inst{n}", f"inst{n}@x.org", "Clave-segura-123")
            PerfilAfiliado.objects.create(usuario=usuario, institucion=nombre, estado=estado)
        respuesta = self.client.get(reverse("quienes_somos"))
        self.assertContains(respuesta, "Instituto Activo")
        self.assertNotContains(respuesta, "Instituto Suspendido")
        self.assertNotContains(respuesta, "Instituto Pendiente")


class ArchivosEstaticosTests(TestCase):
    """Evita que una plantilla pida un archivo que no existe.

    Con DEBUG=False, un archivo faltante no es solo un estilo perdido: la página da error 500."""

    def test_todos_los_estaticos_de_las_plantillas_existen(self):
        import re
        from pathlib import Path
        from django.conf import settings
        from django.contrib.staticfiles import finders

        patron = re.compile(r"""{%\s*static\s+['"]([^'"]+)['"]\s*%}""")
        faltantes = []
        for plantilla in Path(settings.BASE_DIR).rglob("*.html"):
            if any(parte in plantilla.parts for parte in ("staticfiles", "vendor", ".venv", "node_modules")):
                continue
            for ruta in patron.findall(plantilla.read_text(encoding="utf-8")):
                if finders.find(ruta) is None:
                    faltantes.append(f"{plantilla.relative_to(settings.BASE_DIR)} -> {ruta}")
        self.assertEqual(faltantes, [])
