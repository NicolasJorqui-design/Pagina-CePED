from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from afiliacion.models import PerfilAfiliado
from cuentas.models import Usuario
from inicio.testing import entorno_de_pruebas
from pagos.models import PagoCuota


def crear_afiliado(nombre="inst@prueba.org", institucion="Instituto Prueba"):
    usuario = Usuario.objects.create_user(nombre, nombre, "Clave-segura-123", is_active=True, estado="aprobado")
    return usuario, PerfilAfiliado.objects.create(usuario=usuario, institucion=institucion)


@entorno_de_pruebas
class PagarCuotaTests(TestCase):
    def setUp(self):
        self.usuario, self.perfil = crear_afiliado()

    def test_la_pagina_de_pago_carga(self):
        self.assertEqual(self.client.get(reverse("pagar_cuota")).status_code, 200)

    def test_faltan_datos(self):
        respuesta = self.client.post(reverse("pagar_cuota"), {"institucion": "", "email": ""})
        self.assertContains(respuesta, "Completá")
        self.assertEqual(PagoCuota.objects.count(), 0)

    def test_periodo_invalido(self):
        respuesta = self.client.post(reverse("pagar_cuota"), {"institucion": "Instituto Prueba", "email": "a@b.org", "periodo": "diciembre"})
        self.assertContains(respuesta, "AAAA-MM")
        self.assertEqual(PagoCuota.objects.count(), 0)

    def test_institucion_no_asociada(self):
        respuesta = self.client.post(reverse("pagar_cuota"), {"institucion": "Otra", "email": "a@b.org", "periodo": "2026-12"})
        self.assertContains(respuesta, "No encontramos")
        self.assertEqual(PagoCuota.objects.count(), 0)

    @mock.patch("pagos.views.mercadopago.SDK")
    def test_crea_la_cuota_pendiente_y_redirige_a_mercado_pago(self, sdk):
        sdk.return_value.preference.return_value.create.return_value = {
            "response": {"id": "pref-1", "init_point": "https://mp.test/pagar"}
        }
        respuesta = self.client.post(reverse("pagar_cuota"), {"institucion": "instituto prueba", "email": "a@b.org", "periodo": "2026-12"})
        self.assertRedirects(respuesta, "https://mp.test/pagar", fetch_redirect_response=False)
        cuota = PagoCuota.objects.get()
        self.assertEqual((cuota.mes, cuota.anio, cuota.estado), (12, 2026, "pendiente"))
        self.assertEqual(cuota.mp_preference_id, "pref-1")
        self.assertEqual(cuota.afiliado, self.perfil)

    @mock.patch("pagos.views.mercadopago.SDK")
    def test_si_mercado_pago_falla_la_cuota_queda_rechazada(self, sdk):
        sdk.return_value.preference.return_value.create.return_value = {"response": {}}
        respuesta = self.client.post(reverse("pagar_cuota"), {"institucion": "Instituto Prueba", "email": "a@b.org", "periodo": "2026-12"})
        self.assertContains(respuesta, "No se pudo iniciar")
        self.assertEqual(PagoCuota.objects.get().estado, "rechazado")

    def test_no_se_cobra_dos_veces_un_periodo_pago(self):
        PagoCuota.objects.create(afiliado=self.perfil, mes=12, anio=2026, monto=Decimal("15000"), estado="aprobado")
        respuesta = self.client.post(reverse("pagar_cuota"), {"institucion": "Instituto Prueba", "email": "a@b.org", "periodo": "2026-12"})
        self.assertContains(respuesta, "ya figura como paga")
        self.assertEqual(PagoCuota.objects.count(), 1)


@entorno_de_pruebas
class ResultadoPagoTests(TestCase):
    def setUp(self):
        _, self.perfil = crear_afiliado()
        self.cuota = PagoCuota.objects.create(afiliado=self.perfil, mes=12, anio=2026, monto=Decimal("15000"))

    def test_la_url_de_retorno_sola_no_aprueba_el_pago(self):
        self.client.get(reverse("resultado_pago"), {"pago_id": self.cuota.pk, "resultado": "exito", "status": "approved"})
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "pendiente")

    @override_settings(MP_ACCESS_TOKEN="token-de-prueba")
    @mock.patch("pagos.views.mercadopago.SDK")
    def test_se_aprueba_si_mercado_pago_lo_confirma(self, sdk):
        sdk.return_value.payment.return_value.get.return_value = {
            "response": {"status": "approved", "external_reference": str(self.cuota.pk)}
        }
        respuesta = self.client.get(reverse("resultado_pago"), {"pago_id": self.cuota.pk, "payment_id": "123"})
        self.assertEqual(respuesta.status_code, 200)
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "aprobado")
        self.assertEqual(self.cuota.mp_payment_id, "123")
        self.assertIsNotNone(self.cuota.fecha_pago)

    @override_settings(MP_ACCESS_TOKEN="token-de-prueba")
    @mock.patch("pagos.views.mercadopago.SDK")
    def test_no_se_aprueba_si_la_referencia_no_coincide(self, sdk):
        sdk.return_value.payment.return_value.get.return_value = {
            "response": {"status": "approved", "external_reference": "999"}
        }
        self.client.get(reverse("resultado_pago"), {"pago_id": self.cuota.pk, "payment_id": "123"})
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "pendiente")

    def test_pago_inexistente_da_404(self):
        self.assertEqual(self.client.get(reverse("resultado_pago"), {"pago_id": 9999}).status_code, 404)


@entorno_de_pruebas
class CuotasListadosTests(TestCase):
    def setUp(self):
        self.usuario, self.perfil = crear_afiliado()
        _, otro = crear_afiliado("otra@prueba.org", "Otra Institución")
        PagoCuota.objects.create(afiliado=self.perfil, mes=11, anio=2026, monto=Decimal("15000"), estado="aprobado", fecha_pago=timezone.now())
        PagoCuota.objects.create(afiliado=otro, mes=11, anio=2026, monto=Decimal("15000"), estado="pendiente")
        self.admin = Usuario.objects.create_superuser("admin", "admin@ceped.org.ar", "Clave-segura-123")

    def test_mis_cuotas_muestra_solo_las_propias(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.get(reverse("mis_cuotas"))
        self.assertEqual(len(respuesta.context["cuotas"]), 1)

    def test_mis_cuotas_requiere_sesion(self):
        self.assertEqual(self.client.get(reverse("mis_cuotas")).status_code, 302)

    def test_gestion_requiere_administrador(self):
        self.client.force_login(self.usuario)
        self.assertEqual(self.client.get(reverse("gestion_cuotas")).status_code, 302)

    def test_gestion_filtra_por_estado_y_suma_lo_aprobado(self):
        self.client.force_login(self.admin)
        respuesta = self.client.get(reverse("gestion_cuotas"), {"estado": "aprobado"})
        self.assertEqual(len(respuesta.context["cuotas"]), 1)
        self.assertEqual(respuesta.context["total_aprobado"], Decimal("15000"))

    def test_gestion_filtra_por_institucion(self):
        self.client.force_login(self.admin)
        respuesta = self.client.get(reverse("gestion_cuotas"), {"institucion": "otra"})
        self.assertEqual(len(respuesta.context["cuotas"]), 1)

    def test_no_se_repite_una_cuota_activa_del_mismo_periodo(self):
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError), transaction.atomic():
            PagoCuota.objects.create(afiliado=self.perfil, mes=11, anio=2026, monto=Decimal("15000"), estado="pendiente")
