from django.test import TestCase, override_settings
from django.urls import reverse

from afiliacion.models import PerfilAfiliado, SolicitudAfiliacion
from cuentas.models import Usuario
from inicio.testing import entorno_de_pruebas

SOLICITUD = {
    "institucion": "Instituto Prueba", "cuit": "30-12345678-9", "entidad_propietaria": "Asoc. Prueba",
    "provincia": "Salta", "localidad": "Salta", "email": "Contacto@Prueba.org",
    "telefono": "3874000000", "responsable_contacto": "Ana Pérez, Directora",
    "motivo": "ASOCIAR", "mensaje": "Hola",
}


def crear_solicitud(**extra):
    datos = {**SOLICITUD, "email": "contacto@prueba.org"}
    datos.update(extra)
    return SolicitudAfiliacion.objects.create(**datos)


@entorno_de_pruebas
class SolicitudTests(TestCase):
    def test_formulario_publico_registra_la_solicitud(self):
        respuesta = self.client.post(reverse("solicitar_afiliacion"), SOLICITUD)
        self.assertEqual(respuesta.status_code, 302)
        solicitud = SolicitudAfiliacion.objects.get()
        self.assertEqual(solicitud.estado, "pendiente")

    def test_formulario_incompleto_no_guarda(self):
        respuesta = self.client.post(reverse("solicitar_afiliacion"), {**SOLICITUD, "institucion": ""})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(SolicitudAfiliacion.objects.count(), 0)

    def test_correo_invalido_no_guarda(self):
        self.client.post(reverse("solicitar_afiliacion"), {**SOLICITUD, "email": "no-es-correo"})
        self.assertEqual(SolicitudAfiliacion.objects.count(), 0)

    def test_no_permite_repetir_el_cuit_de_una_solicitud_vigente(self):
        crear_solicitud()
        respuesta = self.client.post(
            reverse("solicitar_afiliacion"), {**SOLICITUD, "cuit": "30123456789", "email": "otro@prueba.org"}
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ya hay una solicitud o una institución afiliada con ese CUIT")
        self.assertEqual(SolicitudAfiliacion.objects.count(), 1)

    def test_no_permite_repetir_el_correo_de_una_solicitud_vigente(self):
        crear_solicitud()
        respuesta = self.client.post(
            reverse("solicitar_afiliacion"), {**SOLICITUD, "cuit": "30-99999999-1", "email": "CONTACTO@prueba.org"}
        )
        self.assertContains(respuesta, "Ya hay una solicitud de afiliación con ese correo electrónico")
        self.assertEqual(SolicitudAfiliacion.objects.count(), 1)

    def test_no_permite_solicitar_con_el_cuit_de_una_institucion_afiliada(self):
        usuario = Usuario.objects.create_user("afiliado", "afiliado@x.org", "Clave-segura-123")
        PerfilAfiliado.objects.create(usuario=usuario, institucion="Ya afiliada", cuit="30-12345678-9")
        respuesta = self.client.post(reverse("solicitar_afiliacion"), {**SOLICITUD, "email": "nuevo@prueba.org"})
        self.assertContains(respuesta, "Ya hay una solicitud o una institución afiliada con ese CUIT")
        self.assertEqual(SolicitudAfiliacion.objects.count(), 0)

    def test_una_solicitud_rechazada_permite_volver_a_presentarla(self):
        crear_solicitud(estado="rechazada")
        respuesta = self.client.post(reverse("solicitar_afiliacion"), SOLICITUD)
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(SolicitudAfiliacion.objects.count(), 2)

    def test_una_consulta_general_no_se_bloquea_por_datos_repetidos(self):
        crear_solicitud()
        respuesta = self.client.post(reverse("solicitar_afiliacion"), {**SOLICITUD, "motivo": "CONSULTA"})
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(SolicitudAfiliacion.objects.count(), 2)


@entorno_de_pruebas
class GestionSolicitudesTests(TestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_superuser("admin", "admin@ceped.org.ar", "Clave-segura-123")
        self.solicitud = crear_solicitud()

    def test_gestion_requiere_administrador(self):
        respuesta = self.client.get(reverse("gestion_solicitudes"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)

    @override_settings(
        STORAGES={
            "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
        }
    )
    def test_la_gestion_muestra_los_enlaces_a_los_adjuntos(self):
        # Alcanza con el nombre del archivo: la prueba solo mira el enlace, no escribe en disco.
        solicitud = crear_solicitud(
            email="otro@prueba.org",
            documentacion="solicitudes/documentacion/acta.pdf",
        )
        self.client.force_login(self.admin)
        respuesta = self.client.get(reverse("gestion_solicitudes"))
        self.assertContains(respuesta, "/media/solicitudes/documentacion/acta.pdf")
        self.assertContains(respuesta, "Documentación</a>")
        self.assertNotContains(respuesta, "Imagen</a>")

    def test_una_solicitud_sin_archivos_dice_sin_adjuntos(self):
        self.client.force_login(self.admin)
        respuesta = self.client.get(reverse("gestion_solicitudes"))
        self.assertContains(respuesta, "Sin adjuntos")

    def test_aprobar_crea_usuario_con_clave_aleatoria_y_perfil(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("aprobar_solicitud", args=[self.solicitud.pk]))
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, "aprobada")
        usuario = Usuario.objects.get(email="contacto@prueba.org")
        self.assertTrue(usuario.is_active)
        self.assertEqual(usuario.estado, "aprobado")
        self.assertFalse(usuario.check_password("30123456789"))  # no usa el CUIT como clave
        self.assertFalse(usuario.check_password("ceped2026"))
        self.assertTrue(PerfilAfiliado.objects.filter(usuario=usuario).exists())

    def test_aprobar_dos_veces_no_duplica(self):
        self.client.force_login(self.admin)
        for _ in range(2):
            self.client.post(reverse("aprobar_solicitud", args=[self.solicitud.pk]))
        self.assertEqual(PerfilAfiliado.objects.count(), 1)

    def test_aprobar_por_get_no_cambia_nada(self):
        self.client.force_login(self.admin)
        self.client.get(reverse("aprobar_solicitud", args=[self.solicitud.pk]))
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, "pendiente")

    def test_rechazar(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("rechazar_solicitud", args=[self.solicitud.pk]))
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, "rechazada")
        self.assertFalse(Usuario.objects.filter(email="contacto@prueba.org").exists())


@entorno_de_pruebas
class AccesoAfiliadoTests(TestCase):
    """El ingreso es único (cuentas:login) y lleva a cada rol a su panel."""

    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            "inst@prueba.org", "inst@prueba.org", "Clave-segura-123", is_active=True, estado="aprobado"
        )
        PerfilAfiliado.objects.create(usuario=self.usuario, institucion="Instituto Prueba")
        self.datos = {"username": "inst@prueba.org", "password": "Clave-segura-123"}

    def test_login_correcto_lleva_al_panel_del_afiliado(self):
        respuesta = self.client.post(reverse("cuentas:login"), self.datos)
        self.assertRedirects(respuesta, reverse("panel_afiliado"))

    def test_el_personal_ingresa_por_la_misma_pantalla_y_va_al_panel_interno(self):
        Usuario.objects.create_superuser("admin", "admin@ceped.org.ar", "Clave-segura-123")
        respuesta = self.client.post(reverse("cuentas:login"), {"username": "admin", "password": "Clave-segura-123"})
        self.assertRedirects(respuesta, reverse("inicio:home"))

    def test_login_incorrecto_no_inicia_sesion(self):
        respuesta = self.client.post(reverse("cuentas:login"), {**self.datos, "password": "mala"})
        self.assertContains(respuesta, "No pudimos iniciar sesión")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_next_hacia_otro_sitio_se_ignora(self):
        for destino in ("https://otro.example/", "//otro.example/", "javascript:alert(1)"):
            with self.subTest(destino=destino):
                self.client.logout()
                respuesta = self.client.post(reverse("cuentas:login"), {**self.datos, "next": destino})
                self.assertRedirects(respuesta, reverse("panel_afiliado"))

    def test_next_del_mismo_sitio_se_respeta(self):
        respuesta = self.client.post(reverse("cuentas:login"), {**self.datos, "next": reverse("mis_cuotas")})
        self.assertRedirects(respuesta, reverse("mis_cuotas"))

    def test_las_rutas_de_ingreso_anteriores_llevan_al_ingreso_unico(self):
        for nombre in ("login_afiliado", "login_admin"):
            with self.subTest(ruta=nombre):
                respuesta = self.client.get(reverse(nombre), {"next": "/pagos/cuota/"})
                self.assertEqual(respuesta.status_code, 302)
                self.assertTrue(respuesta.url.startswith(reverse("cuentas:login")))
                self.assertIn("next=%2Fpagos%2Fcuota%2F", respuesta.url)

    def test_el_panel_requiere_sesion(self):
        respuesta = self.client.get(reverse("panel_afiliado"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)

    def test_el_panel_muestra_la_institucion(self):
        self.client.force_login(self.usuario)
        self.assertContains(self.client.get(reverse("panel_afiliado")), "Instituto Prueba")

    def test_bloqueo_tras_cinco_intentos_fallidos(self):
        for _ in range(5):
            self.client.post(reverse("cuentas:login"), {**self.datos, "password": "mala"})
        respuesta = self.client.post(reverse("cuentas:login"), self.datos)
        self.assertEqual(respuesta.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_un_afiliado_no_entra_al_panel_interno(self):
        self.client.force_login(self.usuario)
        self.assertEqual(self.client.get(reverse("inicio:home")).status_code, 403)

    def test_un_afiliado_no_entra_a_la_gestion_y_no_queda_en_un_bucle_de_ingreso(self):
        self.client.force_login(self.usuario)
        for nombre in ("gestion_solicitudes", "gestion_cuotas", "panel_novedades"):
            with self.subTest(vista=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 403)


@entorno_de_pruebas
class AdjuntosPrivadosTests(TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        from django.test import override_settings
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        carpeta = Path(self._tmp.name) / "solicitudes" / "documentacion"
        carpeta.mkdir(parents=True)
        (carpeta / "acta.txt").write_text("contenido reservado", encoding="utf-8")
        (Path(self._tmp.name) / "secreto.txt").write_text("fuera de la carpeta", encoding="utf-8")
        configuracion = override_settings(MEDIA_ROOT=self._tmp.name)
        configuracion.enable()
        self.addCleanup(configuracion.disable)
        self.url = "/media/solicitudes/documentacion/acta.txt"
        self.admin = Usuario.objects.create_superuser("admin", "admin@ceped.org.ar", "Clave-segura-123")

    def test_un_visitante_no_puede_ver_el_adjunto(self):
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta.url)

    def test_un_afiliado_no_puede_ver_el_adjunto(self):
        afiliado = Usuario.objects.create_user("af", "af@x.org", "Clave-segura-123", is_active=True, estado="aprobado")
        self.client.force_login(afiliado)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_el_administrador_puede_verlo(self):
        self.client.force_login(self.admin)
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(b"".join(respuesta.streaming_content), "contenido reservado".encode())

    def test_no_se_puede_salir_de_la_carpeta_de_solicitudes(self):
        self.client.force_login(self.admin)
        for ruta in ("/media/solicitudes/../secreto.txt", "/media/solicitudes/documentacion/../../secreto.txt"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 404)

    def test_archivo_inexistente_da_404(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get("/media/solicitudes/documentacion/no-esta.txt").status_code, 404)
