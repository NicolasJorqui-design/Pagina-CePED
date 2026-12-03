"""Carga datos de ejemplo (mínimo 10 registros por tabla) sin pisar los existentes."""
import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from afiliacion.models import PerfilAfiliado, SolicitudAfiliacion
from novedades.models import Noticia
from pagos.models import PagoCuota

NOTICIAS = [
    # (título, tipo, resumen, contenido, días desde hoy de publicación, días hasta el evento)
    ("CePED presenta su sitio web institucional", "noticia", "La asociación ya tiene su sitio oficial.",
     "CePED presenta su sitio web institucional, con información sobre la asociación, sus servicios y el proceso de afiliación.", 0, None),
    ("Abierta la afiliación de nuevas instituciones", "noticia", "Ya se pueden iniciar solicitudes.",
     "Las instituciones privadas de educación a distancia de Salta pueden conocer los requisitos y enviar su solicitud desde la sección Afiliación.", -7, None),
    ("La Comisión Directiva fijó su plan de trabajo", "noticia", "Se definieron los objetivos del primer año.",
     "Entre los objetivos figuran la organización de un congreso internacional y la integración de las instituciones del sector.", -15, None),
    ("Nuevo canal de consultas para instituciones", "noticia", "Ya funciona el formulario de contacto.",
     "Las instituciones pueden enviar consultas a la asociación desde el formulario del sitio y recibir respuesta por correo.", -20, None),
    ("Se habilitó el pago de la cuota en línea", "noticia", "Las instituciones asociadas pueden pagar con Mercado Pago.",
     "Desde su panel, cada institución asociada puede abonar la cuota mensual y consultar el estado de sus pagos.", -25, None),
    ("Balance del primer semestre de actividades", "noticia", "Resumen de lo realizado por la asociación.",
     "La asociación presentó el resumen de las reuniones, capacitaciones y gestiones realizadas durante el semestre.", -40, None),
    ("Congreso Internacional de Educación a Distancia", "evento", "Fecha y programa a confirmar.",
     "CePED prevé organizar un congreso internacional sobre educación a distancia. La fecha y el programa se informarán en esta sección.", -3, 60),
    ("Webinar para directivos", "evento", "Encuentro virtual para equipos de gestión.",
     "Webinar sobre gestión institucional en la educación a distancia, dirigido a directivos de las instituciones asociadas.", -5, 21),
    ("Taller de herramientas pedagógicas", "evento", "Taller práctico para docentes.",
     "Taller sobre recursos tecnológicos y estrategias pedagógicas para la educación a distancia.", -10, 35),
    ("Jornada de integración de instituciones", "evento", "Encuentro presencial en Salta capital.",
     "Jornada para que las instituciones asociadas se conozcan y compartan experiencias de trabajo.", -12, 45),
    ("Charla sobre normativa de educación a distancia", "evento", "Marco legal vigente en la provincia.",
     "Charla abierta sobre la normativa nacional y provincial que alcanza a las instituciones de educación a distancia.", -14, 28),
    ("Asamblea general de asociados", "evento", "Convocatoria a todas las instituciones.",
     "Asamblea para tratar la memoria, el balance y los proyectos de la asociación.", -18, 75),
]

INSTITUCIONES = [
    ("Instituto Horizonte Salta", "Salta", "Salta"), ("Instituto Andino de Formación", "Salta", "Cafayate"),
    ("Centro Educativo del Valle", "Salta", "Cerrillos"), ("Instituto Norte Digital", "Salta", "Orán"),
    ("Instituto Superior Quebrada", "Salta", "Salta"), ("Centro de Estudios del Noroeste", "Salta", "Tartagal"),
    ("Instituto Virtual Calchaquí", "Salta", "Cachi"), ("Escuela de Oficios Digitales", "Salta", "Metán"),
    ("Instituto Tecnológico del Sur", "Salta", "Rosario de la Frontera"), ("Centro de Capacitación Güemes", "Salta", "General Güemes"),
    ("Instituto Cumbres a Distancia", "Salta", "Salta"), ("Academia Digital Lerma", "Salta", "Rosario de Lerma"),
]
ESTADOS_SOLICITUD = ["pendiente", "pendiente", "pendiente", "aprobada", "aprobada", "rechazada"]


class Command(BaseCommand):
    help = "Agrega noticias, eventos, solicitudes, afiliados y cuotas de ejemplo sin modificar los existentes."

    @transaction.atomic
    def handle(self, *args, **options):
        hoy = timezone.localdate()
        Usuario = get_user_model()
        n_not = n_sol = n_afi = n_cuo = 0

        for titulo, tipo, resumen, contenido, dias, ev in NOTICIAS:
            if Noticia.objects.filter(titulo__iexact=titulo).exists():
                continue
            n = Noticia.objects.create(
                titulo=titulo, tipo=tipo, resumen=resumen, contenido=contenido,
                fecha_evento=hoy + datetime.timedelta(days=ev) if ev else None,
            )
            Noticia.objects.filter(pk=n.pk).update(
                fecha_publicacion=timezone.now() + datetime.timedelta(days=dias)
            )
            n_not += 1

        for i, (inst, prov, loc) in enumerate(INSTITUCIONES, start=1):
            correo = f"contacto{i:02d}@ejemplo.org.ar"
            cuit = f"30-7000{i:04d}-{i % 10}"
            if not SolicitudAfiliacion.objects.filter(email=correo).exists():
                estado = ESTADOS_SOLICITUD[(i - 1) % len(ESTADOS_SOLICITUD)]
                SolicitudAfiliacion.objects.create(
                    institucion=inst, cuit=cuit, entidad_propietaria=f"Asociación {inst}",
                    provincia=prov, localidad=loc, email=correo, telefono=f"38741{i:05d}",
                    responsable_contacto=f"Responsable {i:02d}, Director/a", motivo="ASOCIAR",
                    mensaje="Solicitud de ejemplo cargada para la demostración.",
                    estado=estado, procesado=estado != "pendiente",
                )
                n_sol += 1

            usuario, creado = Usuario.objects.get_or_create(
                username=f"afiliado{i:02d}",
                defaults={"email": correo, "is_active": True, "estado": "aprobado"},
            )
            if creado:
                usuario.set_unusable_password()
                usuario.save()
            perfil, creado_perfil = PerfilAfiliado.objects.get_or_create(
                usuario=usuario, defaults={"institucion": inst, "cuit": cuit, "estado": "activo"}
            )
            n_afi += creado_perfil

            for k in range(2):  # dos cuotas por afiliado: mes anterior (paga) y actual (pendiente)
                mes = ((hoy.month - 2 - k) % 12) + 1
                anio = hoy.year - (1 if mes > hoy.month else 0)
                _, nueva = PagoCuota.objects.get_or_create(
                    afiliado=perfil, mes=mes, anio=anio,
                    defaults={
                        "monto": Decimal("15000.00"),
                        "estado": "aprobado" if k == 1 else "pendiente",
                        "fecha_pago": timezone.now() if k == 1 else None,
                    },
                )
                n_cuo += nueva

        self.stdout.write(self.style.SUCCESS(
            f"Datos de ejemplo: {n_not} novedades, {n_sol} solicitudes, {n_afi} afiliados, {n_cuo} cuotas nuevas. "
            "Los registros existentes se conservaron."
        ))
