from django.db import migrations

PREGUNTAS = [
    (1, "¿Qué es CePED y cuál es su objetivo principal?",
     "CePED es la Asociación Civil de Centros Privados de Educación a Distancia de Salta. Su objetivo principal es brindar representación, fortalecer las competencias pedagógicas y tecnológicas, promover la transparencia y garantizar el desarrollo de las instituciones asociadas ante organismos oficiales."),
    (2, "¿Qué requisitos debe cumplir una institución para afiliarse?",
     "Se requiere presentar la documentación legal del centro educativo (acta de constitución y autorización oficial para operar como institución educativa) y asumir el compromiso formal de respetar los estatutos y participar activamente en las actividades de la asociación."),
    (3, "¿Cómo es el proceso de incorporación de un nuevo asociado?",
     "La institución interesada debe completar el formulario de contacto y solicitud en línea. Una vez recopilada la información, la incorporación o alta definitiva es tratada y resuelta por la Asamblea General Ordinaria mediante resolución correspondiente."),
    (4, "¿Qué servicios y beneficios ofrece la asociación?",
     "Ofrecemos asesoramiento institucional, capacitación continua en formato de webinars, congresos y talleres para docentes y directivos, acceso a recursos educativos compartidos y representación ante autoridades oficiales."),
]

SERVICIOS = [
    (1, "Capacitación y recursos", "bi-mortarboard-fill",
     "Webinars, congresos y talleres para fortalecer las competencias pedagógicas y de gestión de docentes y directivos."),
    (2, "Representación oficial", "bi-shield-check",
     "Defensa y representación de los intereses de las instituciones de educación a distancia ante organismos oficiales."),
    (3, "Red de afiliación", "bi-people-fill",
     "Integración a la comunidad institucional para compartir experiencias, estatutos e innovaciones."),
    (4, "Asesoramiento institucional", "bi-chat-dots",
     "Orientación a las instituciones asociadas sobre gestión y trámites propios de la educación a distancia."),
]


def cargar(apps, schema_editor):
    Pregunta = apps.get_model("core", "PreguntaFrecuente")
    Servicio = apps.get_model("core", "Servicio")
    for orden, pregunta, respuesta in PREGUNTAS:
        Pregunta.objects.get_or_create(pregunta=pregunta, defaults={"respuesta": respuesta, "orden": orden})
    for orden, titulo, icono, descripcion in SERVICIOS:
        Servicio.objects.get_or_create(titulo=titulo, defaults={"descripcion": descripcion, "icono": icono, "orden": orden})


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    # Sin operación inversa destructiva: al deshacer la migración los datos se conservan.
    operations = [migrations.RunPython(cargar, migrations.RunPython.noop)]
