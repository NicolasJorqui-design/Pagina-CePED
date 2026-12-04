"""Carga datos de ejemplo (mínimo 10 registros por tabla) sin pisar los existentes."""
import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from afiliacion.models import PerfilAfiliado, SolicitudAfiliacion
from core.models import PreguntaFrecuente, Servicio
from novedades.models import Noticia
from pagos.models import PagoCuota

NOTICIAS = [
    # (título, tipo, resumen, contenido, días desde hoy de publicación, días hasta el evento)
    ("CePED presenta su sitio web institucional", "noticia", "La asociación ya tiene su sitio oficial.",
        "CePED presenta su sitio web institucional, con información sobre la asociación, sus servicios y el proceso de afiliación.", 0, None),
    ("Abierta la afiliación de nuevas instituciones", "noticia", "Ya se pueden iniciar solicitudes.",
        "Las instituciones privadas de educación a distancia de Salta pueden conocer los requisitos y enviar su solicitud desde la sección Afiliación.", -7, None),
    ("La Comisión Directiva fijó su plan de trabajo", "noticia", "Entre los objetivos figuran la integración de las instituciones del sector y la difusión de sus actividades.",
        "Entre los objetivos figuran la organización de un congreso internacional y la integración de las instituciones del sector.", -15, None),
    ("Nuevo canal de consultas para instituciones", "noticia", "Ya funciona el formulario de contacto.",
        "Las instituciones pueden enviar consultas a la asociación desde el formulario del sitio y recibir respuesta por correo.", -20, None),
    ("Se habilitó el pago de la cuota en línea", "noticia", "Las instituciones asociadas pueden pagar con Mercado Pago.",
        "Desde su panel, cada institución asociada puede abonar la cuota mensual y consultar el estado de sus pagos.", -25, None),
    ("Balance del primer semestre de actividades", "noticia", "Resumen de lo realizado por la asociación.",
        "La asociación presentó el resumen de las reuniones, capacitaciones y gestiones realizadas durante el semestre.", -40, None),
    ("Congreso Internacional de Educación a Distancia", "evento", ("Congreso Internacional de Educación a Distancia", "evento", "Edición realizada recientemente.",
 "CePED realizó recientemente el Congreso Internacional de Educación a Distancia. El programa y los materiales se publicarán en esta sección.", -3, -10),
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
PREGUNTAS_EXTRA = [
    ("¿Cuánto dura el mandato de la Comisión Directiva?",
        "La Comisión Directiva es elegida por la Asamblea General Ordinaria por un período de dos años en funciones."),
    ("¿Qué categorías de asociados existen?",
        "Existen asociados activos (con pleno derecho de voto en asambleas), vitalicios (reconocidos por su permanencia y trayectoria) y honorarios (distinciones otorgadas por la Asamblea)."),
    ("¿Cómo se paga la cuota de la asociación?",
        "Las instituciones asociadas pueden abonar la cuota mensual en línea con Mercado Pago desde la sección Cuotas y consultar el estado de sus pagos en su panel."),
    ("¿Cómo sé si mi solicitud de afiliación fue aprobada?",
        "Cuando la solicitud es aprobada, CePED habilita el usuario de la institución y le entrega una contraseña temporal para ingresar a su panel."),
    ("¿Dónde veo las novedades y los próximos eventos?",
        "En la sección Novedades se publican las noticias de la asociación y el calendario de eventos, con filtro por tipo."),
    ("¿Puedo consultar sin afiliarme?",
        "Sí. Desde el formulario de la sección Afiliación se puede enviar una consulta general indicando ese motivo."),
]

SERVICIOS_EXTRA = [
    ("Congresos y encuentros", "bi-calendar-event", "Organización de congresos y jornadas de integración entre las instituciones del sector."),
    ("Biblioteca de recursos educativos", "bi-journal-text", "Acceso a materiales y recursos educativos compartidos entre las instituciones asociadas."),
    ("Difusión de actividades", "bi-megaphone", "Publicación de las novedades y eventos de las instituciones en el sitio de CePED."),
    ("Cuota en línea", "bi-credit-card", "Pago de la cuota mensual con Mercado Pago y consulta del historial de pagos."),
    ("Panel para instituciones", "bi-person-badge", "Cada institución asociada accede a su panel con sus datos y sus cuotas."),
    ("Acompañamiento en trámites", "bi-chat-dots", "Orientación sobre la documentación necesaria para operar ante los organismos oficiales."),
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

        n_faq = n_srv = 0
        orden = PreguntaFrecuente.objects.count()
        for pregunta, respuesta in PREGUNTAS_EXTRA:
            _, nueva = PreguntaFrecuente.objects.get_or_create(
                pregunta=pregunta, defaults={"respuesta": respuesta, "orden": orden + 1}
            )
            orden += nueva
            n_faq += nueva
        orden = Servicio.objects.count()
        for titulo, icono, descripcion in SERVICIOS_EXTRA:
            _, nuevo = Servicio.objects.get_or_create(
                titulo=titulo, defaults={"descripcion": descripcion, "icono": icono, "orden": orden + 1}
            )
            orden += nuevo
            n_srv += nuevo

        self.stdout.write(self.style.SUCCESS(
            f"Datos de ejemplo: {n_not} novedades, {n_sol} solicitudes, {n_afi} afiliados, {n_cuo} cuotas, {n_faq} preguntas y {n_srv} servicios nuevos. "
            "Los registros existentes se conservaron."
        ))
