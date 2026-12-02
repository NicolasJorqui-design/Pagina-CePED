from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from inicio.testing import entorno_de_pruebas
from .models import PreguntaFrecuente, Servicio


@entorno_de_pruebas
class PaginasPublicasTests(TestCase):
    def test_se_ven_sin_iniciar_sesion(self):
        for nombre in (
            "sitio:inicio",
            "sitio:quienes_somos",
            "sitio:servicios",
            "sitio:contacto",
            "novedades:lista",
            "afiliacion:solicitar",
        ):
            with self.subTest(nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)

    def test_inicio_muestra_mision_vision_y_accesos_rapidos(self):
        respuesta = self.client.get(reverse("sitio:inicio"))
        self.assertContains(respuesta, "Misión")
        self.assertContains(respuesta, "Visión")
        for nombre in ("afiliacion:solicitar", "novedades:lista", "sitio:contacto", "sitio:servicios"):
            self.assertContains(respuesta, reverse(nombre))

    def test_el_menu_publico_aparece_y_el_de_gestion_no(self):
        respuesta = self.client.get(reverse("sitio:inicio"))
        self.assertContains(respuesta, "Quiénes somos")
        self.assertContains(respuesta, "Noticias y eventos")
        self.assertNotContains(respuesta, "Gestión interna")

    def test_quienes_somos_describe_la_estructura(self):
        respuesta = self.client.get(reverse("sitio:quienes_somos"))
        for texto in ("Comisión Directiva", "Comisión Revisora de Cuentas", "Junta Electoral", "diciembre de 2025"):
            self.assertContains(respuesta, texto)

    def test_pagina_inexistente_muestra_el_error_amigable(self):
        self.assertEqual(self.client.get("/no-existe/").status_code, 404)


@entorno_de_pruebas
class ServiciosTests(TestCase):
    def test_hay_contenido_inicial_cargado_por_la_migracion(self):
        self.assertGreaterEqual(Servicio.objects.count(), 5)
        self.assertGreaterEqual(PreguntaFrecuente.objects.count(), 5)

    def test_solo_muestra_servicios_activos_y_en_orden(self):
        Servicio.objects.all().delete()
        Servicio.objects.create(titulo="Segundo", descripcion="b", orden=2)
        Servicio.objects.create(titulo="Primero", descripcion="a", orden=1)
        Servicio.objects.create(titulo="Oculto", descripcion="c", orden=3, activo=False)
        respuesta = self.client.get(reverse("sitio:servicios"))
        contenido = respuesta.content.decode()
        self.assertNotContains(respuesta, "Oculto")
        self.assertLess(contenido.index("Primero"), contenido.index("Segundo"))

    def test_sin_servicios_muestra_un_mensaje(self):
        Servicio.objects.all().delete()
        self.assertContains(self.client.get(reverse("sitio:servicios")), "Estamos preparando esta sección")


@entorno_de_pruebas
class ContactoTests(TestCase):
    def test_muestra_preguntas_activas_en_orden(self):
        PreguntaFrecuente.objects.all().delete()
        PreguntaFrecuente.objects.create(pregunta="¿Segunda?", respuesta="r2", orden=2)
        PreguntaFrecuente.objects.create(pregunta="¿Primera?", respuesta="r1", orden=1)
        PreguntaFrecuente.objects.create(pregunta="¿Oculta?", respuesta="r3", orden=3, activa=False)
        respuesta = self.client.get(reverse("sitio:contacto"))
        contenido = respuesta.content.decode()
        self.assertNotContains(respuesta, "¿Oculta?")
        self.assertLess(contenido.index("¿Primera?"), contenido.index("¿Segunda?"))

    def test_muestra_datos_de_contacto_mapa_y_formulario(self):
        respuesta = self.client.get(reverse("sitio:contacto"))
        self.assertContains(respuesta, settings.CONTACT_EMAIL)
        self.assertContains(respuesta, "openstreetmap.org")
        self.assertContains(respuesta, reverse("afiliacion:consulta"))
        self.assertContains(respuesta, "Enviar consulta")
