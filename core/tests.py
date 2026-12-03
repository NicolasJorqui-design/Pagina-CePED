from django.test import TestCase
from django.urls import reverse

from inicio.testing import entorno_de_pruebas


@entorno_de_pruebas
class PaginasPublicasTests(TestCase):
    def test_paginas_publicas_responden(self):
        for nombre in ("inicio", "quienes_somos", "preguntas_frecuentes"):
            with self.subTest(pagina=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)

    def test_pagina_inexistente_muestra_404_propio(self):
        respuesta = self.client.get("/no-existe/")
        self.assertEqual(respuesta.status_code, 404)

    def test_preguntas_frecuentes_tiene_un_solo_bloque_de_contenido(self):
        respuesta = self.client.get(reverse("preguntas_frecuentes"))
        self.assertContains(respuesta, 'id="accordionFAQ"', count=1)
