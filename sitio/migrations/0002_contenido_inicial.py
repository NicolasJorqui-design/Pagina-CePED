"""Contenido institucional inicial (servicios y preguntas frecuentes) tomado del Estatuto
y de las entrevistas con CePED. Se puede editar después desde la administración."""

from django.db import migrations

SERVICIOS = [
    ("Capacitación y recursos educativos",
     "Impulsamos webinars, congresos y seminarios para fortalecer las competencias pedagógicas, tecnológicas y de gestión de docentes, directivos y personal administrativo de las instituciones asociadas."),
    ("Asesoramiento legal y pedagógico",
     "Acompañamos a las instituciones asociadas con orientación legal y pedagógica en temas vinculados con la educación a distancia."),
    ("Representación ante autoridades",
     "Representamos a los institutos asociados ante organismos públicos y privados, nacionales e internacionales, en asuntos de educación a distancia."),
    ("Cooperación e intercambio entre instituciones",
     "Promovemos el intercambio de experiencias entre los asociados en materias académicas, administrativas, tecnológicas y de gestión institucional."),
    ("Convenios interjurisdiccionales",
     "Impulsamos y representamos a las instituciones asociadas en la gestión de convenios ante el Ministerio de Educación para ampliar y desarrollar carreras en otras jurisdicciones."),
    ("Derechos del socio activo",
     "Los socios activos tienen voz y voto en las Asambleas, participan en comisiones de trabajo y acceden a aranceles diferenciales."),
]

PREGUNTAS = [
    ("¿Qué es CePED y cuál es su objetivo?",
     "CePED es la Asociación Civil Centros Privados de Educación a Distancia de Salta, que funciona desde diciembre de 2025. Su objeto es promover, coordinar, representar y defender los intereses comunes de los institutos privados de educación a distancia que la integran, fomentando su calidad, innovación y reconocimiento."),
    ("¿Qué requisitos debe cumplir una institución para afiliarse?",
     "Debe contar con reconocimiento oficial para operar como institución educativa, tener un objeto compatible con el de la asociación, presentar el aval de dos socios activos, suscribir el estatuto y abonar la matrícula de ingreso y la cuota social. También debe presentar la documentación legal del centro, como el acta de constitución y la autorización oficial."),
    ("¿Cómo es el proceso de incorporación?",
     "La institución completa el formulario de solicitud. La Secretaría verifica los requisitos y elabora un informe de admisibilidad; luego la Comisión Directiva resuelve la incorporación y se notifica a la institución. El trámite lleva alrededor de 30 días."),
    ("¿Cuánto cuesta asociarse?",
     "Se abona una matrícula de ingreso y una cuota mensual. Los montos los fija la Asamblea General; podés consultarlos en la Secretaría o desde el formulario de contacto."),
    ("¿Qué categorías de asociados existen?",
     "Existen asociados Activos, Vitalicios y Honorarios."),
    ("¿Cuánto dura el mandato de la Comisión Directiva?",
     "Dos años. Sus integrantes se designan en Asamblea General Ordinaria."),
    ("¿Cómo me comunico con la asociación?",
     "Podés escribirnos desde el formulario de esta página o al correo institucional que figura en los datos de contacto."),
]


def cargar(apps, schema_editor):
    Servicio = apps.get_model("sitio", "Servicio")
    Pregunta = apps.get_model("sitio", "PreguntaFrecuente")
    if not Servicio.objects.exists():
        for orden, (titulo, descripcion) in enumerate(SERVICIOS, start=1):
            Servicio.objects.create(titulo=titulo, descripcion=descripcion, orden=orden)
    if not Pregunta.objects.exists():
        for orden, (pregunta, respuesta) in enumerate(PREGUNTAS, start=1):
            Pregunta.objects.create(pregunta=pregunta, respuesta=respuesta, orden=orden)


class Migration(migrations.Migration):
    dependencies = [("sitio", "0001_initial")]
    operations = [migrations.RunPython(cargar, migrations.RunPython.noop)]
