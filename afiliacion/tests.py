from unittest import mock

from django.conf import settings
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from inicio.testing import entorno_de_pruebas
from cuentas.models import Usuario
from .models import SolicitudAfiliacion

DATOS = {
    "institucion": "Instituto Demo",
    "entidad_propietaria": "Asociación Demo",
    "provincia": "Salta",
    "localidad": "Salta",
    "email": "Contacto@Demo.org",
    "telefono": "387 4000000",
    "responsable_contacto": "Ana Pérez, Directora",
    "mensaje": "",
}


def crear(**extra):
    datos = {**DATOS, "motivo": "asociar"}
    datos.update(extra)
    return SolicitudAfiliacion.objects.create(**datos)


@entorno_de_pruebas
class FormularioPublicoTests(TestCase):
    def test_una_solicitud_valida_se_guarda_avisa_y_muestra_exito(self):
        respuesta = self.client.post(reverse("afiliacion:solicitar"), DATOS, follow=True)
        self.assertRedirects(respuesta, reverse("afiliacion:solicitar"))
        self.assertContains(respuesta, "Recibimos tu solicitud")
        solicitud = SolicitudAfiliacion.objects.get()
        self.assertEqual(solicitud.email, "contacto@demo.org")
        self.assertFalse(solicitud.atendida)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [settings.CONTACT_EMAIL])
        self.assertIn("Instituto Demo", mail.outbox[0].subject)

    def test_los_datos_invalidos_no_se_guardan_y_se_explican(self):
        invalidos = {**DATOS, "email": "no-es-un-correo", "telefono": "abc", "institucion": ""}
        respuesta = self.client.post(reverse("afiliacion:solicitar"), invalidos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ingresá un teléfono válido")
        self.assertEqual(SolicitudAfiliacion.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_los_campos_obligatorios_se_validan(self):
        respuesta = self.client.post(reverse("afiliacion:solicitar"), {})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Este campo es obligatorio")

    def test_si_falla_el_correo_la_solicitud_igual_se_guarda(self):
        with mock.patch("afiliacion.services.send_mail", side_effect=OSError("sin red")), self.assertLogs(
            "afiliacion.services", level="ERROR"
        ):
            respuesta = self.client.post(reverse("afiliacion:solicitar"), DATOS)
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(SolicitudAfiliacion.objects.count(), 1)

    def test_la_solicitud_queda_como_afiliacion_sin_elegir_motivo(self):
        respuesta = self.client.get(reverse("afiliacion:solicitar"))
        self.assertNotContains(respuesta, 'name="motivo"')
        self.client.post(reverse("afiliacion:solicitar"), DATOS)
        self.assertEqual(SolicitudAfiliacion.objects.get().motivo, "asociar")

    def test_la_pagina_muestra_requisitos_y_proceso(self):
        respuesta = self.client.get(reverse("afiliacion:solicitar"))
        for texto in ("aval de dos socios activos", "Comisión Directiva resuelve", "matrícula de ingreso"):
            self.assertContains(respuesta, texto)


@entorno_de_pruebas
class ConsultaTests(TestCase):
    datos = {
        "institucion": "Instituto Demo",
        "responsable_contacto": "Ana Pérez, Directora",
        "email": "ana@demo.org",
        "mensaje": "¿Cuánto cuesta la cuota?",
    }

    def test_una_consulta_valida_vuelve_a_contacto(self):
        respuesta = self.client.post(reverse("afiliacion:consulta"), self.datos, follow=True)
        self.assertRedirects(respuesta, reverse("sitio:contacto"))
        self.assertContains(respuesta, "Recibimos tu consulta")
        consulta = SolicitudAfiliacion.objects.get()
        self.assertEqual(consulta.motivo, "consulta")
        self.assertEqual(consulta.telefono, "")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Consulta general", mail.outbox[0].subject)

    def test_una_consulta_no_pide_provincia_ni_localidad(self):
        respuesta = self.client.get(reverse("sitio:contacto"))
        self.assertNotContains(respuesta, 'name="provincia"')
        self.assertNotContains(respuesta, 'name="localidad"')

    def test_una_consulta_necesita_mensaje_y_correo_valido(self):
        respuesta = self.client.post(reverse("afiliacion:consulta"), {**self.datos, "mensaje": "", "email": "mal"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Este campo es obligatorio")
        self.assertEqual(SolicitudAfiliacion.objects.count(), 0)

    def test_el_formulario_de_consulta_se_ve(self):
        self.assertEqual(self.client.get(reverse("afiliacion:consulta")).status_code, 200)


@entorno_de_pruebas
class GestionInternaTests(TestCase):
    def setUp(self):
        self.operador = Usuario.objects.create_user(
            "operador", "op@ceped.org.ar", "Clave-segura-123", is_active=True, estado="aprobado"
        )

    def test_requiere_iniciar_sesion(self):
        s = crear()
        for url in (reverse("afiliacion:lista"), reverse("afiliacion:detalle", args=[s.pk])):
            respuesta = self.client.get(url)
            self.assertEqual(respuesta.status_code, 302)
            self.assertIn(reverse("cuentas:login"), respuesta.url)
        self.assertEqual(self.client.post(reverse("afiliacion:estado", args=[s.pk])).status_code, 302)
        s.refresh_from_db()
        self.assertFalse(s.atendida)

    def test_el_operador_ve_y_filtra_las_solicitudes(self):
        crear(institucion="Pendiente SA")
        atendida = crear(institucion="Atendida SA")
        atendida.marcar_atendida(self.operador)
        self.client.force_login(self.operador)
        todas = self.client.get(reverse("afiliacion:lista"))
        self.assertContains(todas, "Pendiente SA")
        self.assertContains(todas, "Atendida SA")
        solo_pendientes = self.client.get(reverse("afiliacion:lista"), {"estado": "pendientes"})
        self.assertContains(solo_pendientes, "Pendiente SA")
        self.assertNotContains(solo_pendientes, "Atendida SA")
        solo_atendidas = self.client.get(reverse("afiliacion:lista"), {"estado": "atendidas"})
        self.assertNotContains(solo_atendidas, "Pendiente SA")

    def test_filtra_por_motivo(self):
        crear(institucion="Quiere asociarse")
        crear(institucion="Solo consulta", motivo="consulta")
        self.client.force_login(self.operador)
        respuesta = self.client.get(reverse("afiliacion:lista"), {"motivo": "consulta"})
        self.assertContains(respuesta, "Solo consulta")
        self.assertNotContains(respuesta, "Quiere asociarse")

    def test_marcar_atendida_y_reabrir(self):
        s = crear()
        self.client.force_login(self.operador)
        self.client.post(reverse("afiliacion:estado", args=[s.pk]), {"accion": "atender"})
        s.refresh_from_db()
        self.assertTrue(s.atendida)
        self.assertEqual(s.atendida_por, self.operador)
        self.assertIsNotNone(s.fecha_atencion)
        self.client.post(reverse("afiliacion:estado", args=[s.pk]), {"accion": "reabrir"})
        s.refresh_from_db()
        self.assertFalse(s.atendida)
        self.assertIsNone(s.atendida_por)

    def test_cambiar_el_estado_no_acepta_get(self):
        s = crear()
        self.client.force_login(self.operador)
        self.assertEqual(self.client.get(reverse("afiliacion:estado", args=[s.pk])).status_code, 405)

    def test_el_detalle_muestra_los_datos(self):
        s = crear(mensaje="Hola equipo")
        self.client.force_login(self.operador)
        respuesta = self.client.get(reverse("afiliacion:detalle", args=[s.pk]))
        self.assertContains(respuesta, "Instituto Demo")
        self.assertContains(respuesta, "Hola equipo")
        self.assertContains(respuesta, "Marcar como atendida")
