import datetime

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from novedades.models import Noticia

EJEMPLOS = [
    # (título, tipo, resumen, contenido, días desde hoy de publicación, días hasta el evento)
    ("Ejemplo: CePED ya tiene sitio web", "noticia",
     "La asociación presenta su sitio institucional.",
     "CePED presenta su sitio web institucional, con información sobre la asociación, sus servicios y el proceso de afiliación.", 0, None),
    ("Ejemplo: abierta la afiliación de nuevas instituciones", "noticia",
     "Las instituciones interesadas ya pueden iniciar su solicitud.",
     "Las instituciones privadas de educación a distancia de Salta pueden conocer los requisitos y enviar su solicitud desde la sección Afiliación.", -7, None),
    ("Ejemplo: la Comisión Directiva fijó su plan de trabajo", "noticia",
     "Se definieron los objetivos del primer año de actividad.",
     "Entre los objetivos figuran la organización de un congreso internacional y la integración de las instituciones del sector.", -15, None),
    ("Ejemplo: Congreso Internacional de Educación a Distancia", "evento",
     "Fecha y programa a confirmar.",
     "CePED prevé organizar un congreso internacional sobre educación a distancia. La fecha y el programa se informarán en esta sección.", -3, 60),
    ("Ejemplo: webinar para directivos", "evento",
     "Encuentro virtual para equipos de gestión.",
     "Webinar sobre gestión institucional en la educación a distancia, dirigido a directivos de las instituciones asociadas.", -5, 21),
    ("Ejemplo: taller de herramientas pedagógicas", "evento",
     "Taller práctico para docentes.",
     "Taller sobre recursos tecnológicos y estrategias pedagógicas para la educación a distancia.", -10, 35),
]


class Command(BaseCommand):
    help = "Agrega noticias y eventos de ejemplo sin modificar registros existentes. No crea cuentas."

    def add_arguments(self, parser):
        parser.add_argument("--usuario", required=True, help="Nombre del administrador existente")

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            usuario = get_user_model().objects.get(
                username=options["usuario"], is_superuser=True, is_active=True
            )
        except get_user_model().DoesNotExist:
            raise CommandError("Primero creá un administrador con createsuperuser.")
        hoy = timezone.localdate()
        nuevas = 0
        for titulo, tipo, resumen, contenido, publicado_dias, evento_dias in EJEMPLOS:
            if Noticia.objects.filter(titulo__iexact=titulo).exists():
                continue
            Noticia.objects.create(
                titulo=titulo,
                tipo=tipo,
                resumen=resumen,
                contenido=contenido,
                fecha_publicacion=hoy + datetime.timedelta(days=publicado_dias),
                fecha_evento=hoy + datetime.timedelta(days=evento_dias) if evento_dias else None,
                creado_por=usuario,
                actualizado_por=usuario,
            )
            nuevas += 1
        self.stdout.write(
            self.style.SUCCESS(f"Ejemplos disponibles ({nuevas} nuevos); los registros existentes se conservaron.")
        )
