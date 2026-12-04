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
        self.client.force_login(self.usuario)

    def test_sin_sesion_pide_ingresar(self):
        self.client.logout()
        respuesta = self.client.get(reverse("pagar_cuota"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)
        respuesta = self.client.post(reverse("pagar_cuota"), {"email": "a@b.org", "periodo": "2026-12"})
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(PagoCuota.objects.count(), 0)

    def test_la_pagina_de_pago_carga_con_la_institucion_del_perfil(self):
        respuesta = self.client.get(reverse("pagar_cuota"))
        self.assertContains(respuesta, "Instituto Prueba")
        self.assertNotContains(respuesta, 'name="institucion"')

    def test_un_usuario_sin_perfil_de_afiliado_no_paga(self):
        admin = Usuario.objects.create_superuser("admin", "admin@ceped.org.ar", "Clave-segura-123")
        self.client.force_login(admin)
        respuesta = self.client.post(reverse("pagar_cuota"), {"email": "a@b.org", "periodo": "2026-12"})
        self.assertRedirects(respuesta, reverse("solicitar_afiliacion"), fetch_redirect_response=False)
        self.assertEqual(PagoCuota.objects.count(), 0)

    def test_un_afiliado_suspendido_no_paga(self):
        self.perfil.estado = "suspendido"
        self.perfil.save()
        respuesta = self.client.post(reverse("pagar_cuota"), {"email": "a@b.org", "periodo": "2026-12"})
        self.assertRedirects(respuesta, reverse("panel_afiliado"), fetch_redirect_response=False)
        self.assertEqual(PagoCuota.objects.count(), 0)

    def test_faltan_datos(self):
        respuesta = self.client.post(reverse("pagar_cuota"), {"email": ""})
        self.assertContains(respuesta, "Completá")
        self.assertEqual(PagoCuota.objects.count(), 0)

    def test_periodo_invalido(self):
        respuesta = self.client.post(reverse("pagar_cuota"), {"email": "a@b.org", "periodo": "diciembre"})
        self.assertContains(respuesta, "AAAA-MM")
        self.assertEqual(PagoCuota.objects.count(), 0)

    @mock.patch("pagos.views.mercadopago.SDK")
    def test_la_institucion_enviada_en_el_formulario_se_ignora(self, sdk):
        sdk.return_value.preference.return_value.create.return_value = {
            "response": {"id": "pref-1", "init_point": "https://mp.test/pagar"}
        }
        _, otra = crear_afiliado("otra@prueba.org", "Otra Institución")
        self.client.post(reverse("pagar_cuota"), {"institucion": "Otra Institución", "email": "a@b.org", "periodo": "2026-12"})
        cuota = PagoCuota.objects.get()
        self.assertEqual(cuota.afiliado, self.perfil)
        self.assertFalse(PagoCuota.objects.filter(afiliado=otra).exists())

    @mock.patch("pagos.views.mercadopago.SDK")
    def test_crea_la_cuota_pendiente_y_redirige_a_mercado_pago(self, sdk):
        sdk.return_value.preference.return_value.create.return_value = {
            "response": {"id": "pref-1", "init_point": "https://mp.test/pagar"}
        }
        respuesta = self.client.post(reverse("pagar_cuota"), {"email": "a@b.org", "periodo": "2026-12"})
        self.assertRedirects(respuesta, "https://mp.test/pagar", fetch_redirect_response=False)
        cuota = PagoCuota.objects.get()
        self.assertEqual((cuota.mes, cuota.anio, cuota.estado), (12, 2026, "pendiente"))
        self.assertEqual(cuota.mp_preference_id, "pref-1")
        self.assertEqual(cuota.afiliado, self.perfil)
        self.assertEqual(cuota.registrado_por, self.usuario)

    @mock.patch("pagos.views.mercadopago.SDK")
    def test_si_mercado_pago_falla_la_cuota_queda_rechazada(self, sdk):
        sdk.return_value.preference.return_value.create.return_value = {"response": {}}
        respuesta = self.client.post(reverse("pagar_cuota"), {"email": "a@b.org", "periodo": "2026-12"})
        self.assertContains(respuesta, "No se pudo iniciar")
        self.assertEqual(PagoCuota.objects.get().estado, "rechazado")

    def test_no_se_cobra_dos_veces_un_periodo_pago(self):
        PagoCuota.objects.create(afiliado=self.perfil, mes=12, anio=2026, monto=Decimal("15000"), estado="aprobado")
        respuesta = self.client.post(reverse("pagar_cuota"), {"email": "a@b.org", "periodo": "2026-12"})
        self.assertContains(respuesta, "ya figura como paga")
        self.assertEqual(PagoCuota.objects.count(), 1)


@entorno_de_pruebas
class ResultadoPagoTests(TestCase):
    def setUp(self):
        self.usuario, self.perfil = crear_afiliado()
        self.client.force_login(self.usuario)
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

    @override_settings(MP_ACCESS_TOKEN="token-de-prueba")
    @mock.patch("pagos.views.mercadopago.SDK")
    def test_una_cuota_anulada_no_vuelve_a_cambiar_de_estado(self, sdk):
        admin = Usuario.objects.create_superuser("admin", "admin@ceped.org.ar", "Clave-segura-123")
        self.cuota.anular("Pago registrado por error", admin, admin)
        sdk.return_value.payment.return_value.get.return_value = {
            "response": {"status": "approved", "external_reference": str(self.cuota.pk)}
        }
        self.client.get(reverse("resultado_pago"), {"pago_id": self.cuota.pk, "payment_id": "123"})
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "anulada")

    def test_pago_inexistente_da_404(self):
        self.assertEqual(self.client.get(reverse("resultado_pago"), {"pago_id": 9999}).status_code, 404)

    def test_sin_sesion_pide_ingresar(self):
        self.client.logout()
        respuesta = self.client.get(reverse("resultado_pago"), {"pago_id": self.cuota.pk})
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)

    def test_otro_afiliado_no_puede_abrir_la_cuota(self):
        otro, _ = crear_afiliado("otra@prueba.org", "Otro Instituto")
        self.client.force_login(otro)
        respuesta = self.client.get(reverse("resultado_pago"), {"pago_id": self.cuota.pk})
        self.assertEqual(respuesta.status_code, 404)

    @override_settings(MP_ACCESS_TOKEN="token-de-prueba")
    @mock.patch("pagos.views.mercadopago.SDK")
    def test_una_cuota_aprobada_no_vuelve_a_rechazado(self, sdk):
        self.cuota.estado = "aprobado"
        self.cuota.save()
        sdk.return_value.payment.return_value.get.return_value = {
            "response": {"status": "rejected", "external_reference": str(self.cuota.pk)}
        }
        self.client.get(reverse("resultado_pago"), {"pago_id": self.cuota.pk, "payment_id": "123"})
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "aprobado")

    def test_una_cuota_rechazada_no_vuelve_a_pendiente(self):
        self.cuota.estado = "rechazado"
        self.cuota.save()
        self.client.get(reverse("resultado_pago"), {"pago_id": self.cuota.pk})
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "rechazado")


@entorno_de_pruebas
class ActualizarEstadoCuotaTests(TestCase):
    def setUp(self):
        self.usuario, self.perfil = crear_afiliado()
        self.client.force_login(self.usuario)
        self.cuota = PagoCuota.objects.create(afiliado=self.perfil, mes=12, anio=2026, monto=Decimal("15000"))
        self.url = reverse("actualizar_estado_cuota", args=[self.cuota.pk])

    def _mp(self, sdk, buscados, estado_al_consultar="approved", referencia=None):
        """Simula Mercado Pago: lo que devuelve la búsqueda y la consulta del pago por su número."""
        pago = sdk.return_value.payment.return_value
        pago.search.return_value = {"response": {"results": buscados}}
        pago.get.return_value = {
            "response": {"status": estado_al_consultar, "external_reference": referencia or str(self.cuota.pk)}
        }

    @override_settings(MP_ACCESS_TOKEN="token-de-prueba")
    @mock.patch("pagos.views.mercadopago.SDK")
    def test_se_aprueba_si_mercado_pago_encuentra_el_pago(self, sdk):
        self._mp(sdk, [{"id": 123, "status": "approved", "external_reference": str(self.cuota.pk)}])
        respuesta = self.client.post(self.url)
        self.assertRedirects(respuesta, reverse("mis_cuotas"))
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "aprobado")
        self.assertEqual(self.cuota.mp_payment_id, "123")
        self.assertIsNotNone(self.cuota.fecha_pago)

    @override_settings(MP_ACCESS_TOKEN="token-de-prueba")
    @mock.patch("pagos.views.mercadopago.SDK")
    def test_sin_pagos_aprobados_la_cuota_sigue_pendiente(self, sdk):
        self._mp(sdk, [])
        self.client.post(self.url)
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "pendiente")

    @override_settings(MP_ACCESS_TOKEN="token-de-prueba")
    @mock.patch("pagos.views.mercadopago.SDK")
    def test_un_pago_de_otra_cuota_no_aprueba_esta(self, sdk):
        self._mp(sdk, [{"id": 123, "status": "approved", "external_reference": "999"}], referencia="999")
        self.client.post(self.url)
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "pendiente")

    @override_settings(MP_ACCESS_TOKEN="token-de-prueba")
    @mock.patch("pagos.views.mercadopago.SDK")
    def test_si_la_consulta_falla_no_se_toca_el_estado(self, sdk):
        sdk.return_value.payment.return_value.search.side_effect = RuntimeError("sin red")
        respuesta = self.client.post(self.url)
        self.assertRedirects(respuesta, reverse("mis_cuotas"))
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "pendiente")

    @override_settings(MP_ACCESS_TOKEN="token-de-prueba")
    @mock.patch("pagos.views.mercadopago.SDK")
    def test_una_cuota_que_no_esta_pendiente_no_consulta_a_mercado_pago(self, sdk):
        self.cuota.estado = "rechazado"
        self.cuota.save()
        self.client.post(self.url)
        sdk.assert_not_called()
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "rechazado")

    def test_otro_afiliado_no_puede_actualizar_la_cuota(self):
        otro, _ = crear_afiliado("otra@prueba.org", "Otro Instituto")
        self.client.force_login(otro)
        self.assertEqual(self.client.post(self.url).status_code, 404)

    def test_solo_acepta_post_y_pide_sesion(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.client.logout()
        respuesta = self.client.post(self.url)
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)

    def test_el_listado_ofrece_el_boton_solo_en_cuotas_pendientes(self):
        self.assertContains(self.client.get(reverse("mis_cuotas")), "Actualizar estado")
        self.cuota.estado = "aprobado"
        self.cuota.save()
        self.assertNotContains(self.client.get(reverse("mis_cuotas")), "Actualizar estado")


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
        self.assertEqual(self.client.get(reverse("gestion_cuotas")).status_code, 403)
        self.client.logout()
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


@entorno_de_pruebas
class AnulacionYProteccionTests(TestCase):
    def setUp(self):
        self.usuario, self.perfil = crear_afiliado()
        self.admin = Usuario.objects.create_superuser("admin", "admin@ceped.org.ar", "Clave-segura-123")
        self.cuota = PagoCuota.objects.create(
            afiliado=self.perfil, mes=11, anio=2026, monto=Decimal("15000"), estado="aprobado", fecha_pago=timezone.now()
        )
        self.url = reverse("anular_cuota", args=[self.cuota.pk])

    def test_anular_conserva_el_registro_con_motivo_quien_y_cuando(self):
        self.client.force_login(self.admin)
        respuesta = self.client.post(self.url, {"motivo": "Pago cargado por error", "autorizado_por": self.admin.pk})
        self.assertRedirects(respuesta, reverse("gestion_cuotas"))
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "anulada")
        self.assertEqual(self.cuota.motivo_anulacion, "Pago cargado por error")
        self.assertEqual(self.cuota.anulado_por, self.admin)
        self.assertEqual(self.cuota.autorizado_por, self.admin)
        self.assertIsNotNone(self.cuota.fecha_anulacion)
        self.assertEqual(PagoCuota.objects.count(), 1)

    def test_sin_motivo_no_se_anula(self):
        self.client.force_login(self.admin)
        respuesta = self.client.post(self.url, {"motivo": "  ", "autorizado_por": self.admin.pk})
        self.assertEqual(respuesta.status_code, 200)
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "aprobado")

    def test_quien_autoriza_debe_ser_personal_administrador(self):
        self.client.force_login(self.admin)
        respuesta = self.client.post(self.url, {"motivo": "Pago cargado por error", "autorizado_por": self.usuario.pk})
        self.assertEqual(respuesta.status_code, 200)
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "aprobado")

    def test_un_afiliado_o_un_visitante_no_pueden_anular(self):
        datos = {"motivo": "Pago cargado por error", "autorizado_por": self.admin.pk}
        self.assertEqual(self.client.post(self.url, datos).status_code, 302)
        self.client.force_login(self.usuario)
        self.assertEqual(self.client.post(self.url, datos).status_code, 403)
        self.cuota.refresh_from_db()
        self.assertEqual(self.cuota.estado, "aprobado")

    def test_una_cuota_ya_anulada_no_se_anula_de_nuevo(self):
        self.cuota.anular("Primer motivo", self.admin, self.admin)
        with self.assertRaises(ValueError):
            self.cuota.anular("Otro motivo", self.admin, self.admin)
        self.client.force_login(self.admin)
        self.assertRedirects(self.client.get(self.url), reverse("gestion_cuotas"))

    def test_despues_de_anular_se_puede_volver_a_cobrar_el_periodo(self):
        self.cuota.anular("Pago cargado por error", self.admin, self.admin)
        PagoCuota.objects.create(afiliado=self.perfil, mes=11, anio=2026, monto=Decimal("15000"))
        self.assertEqual(PagoCuota.objects.filter(afiliado=self.perfil, mes=11, anio=2026).count(), 2)

    def test_un_afiliado_con_cuotas_no_se_puede_borrar(self):
        from django.db.models import ProtectedError
        with self.assertRaises(ProtectedError):
            self.perfil.delete()
        with self.assertRaises(ProtectedError):
            self.usuario.delete()
        self.assertEqual(PagoCuota.objects.count(), 1)

    def test_en_el_administrador_las_cuotas_son_solo_consulta(self):
        from django.contrib import admin
        from django.test import RequestFactory
        modelo = admin.site._registry[PagoCuota]
        peticion = RequestFactory().get("/admin/")
        peticion.user = self.admin
        self.assertFalse(modelo.has_delete_permission(peticion, self.cuota))
        self.assertFalse(modelo.has_change_permission(peticion, self.cuota))
        self.assertFalse(modelo.has_add_permission(peticion))