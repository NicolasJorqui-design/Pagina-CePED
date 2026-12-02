import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def enviar_aviso(solicitud):
    """Avisa al correo institucional que llegó una solicitud. Si el envío falla, queda registrado
    pero no se pierde la solicitud (ya está guardada en la base de datos)."""
    asunto = f"[{settings.SITE_NAME}] {solicitud.get_motivo_display()}: {solicitud.institucion}"
    cuerpo = (
        f"Institución: {solicitud.institucion}\n"
        f"Entidad propietaria: {solicitud.entidad_propietaria or '(no informada)'}\n"
        f"Ubicación: {', '.join(x for x in (solicitud.localidad, solicitud.provincia) if x) or '(no informada)'}\n"
        f"Correo: {solicitud.email}\n"
        f"Teléfono: {solicitud.telefono or '(no informado)'}\n"
        f"Responsable: {solicitud.responsable_contacto}\n"
        f"Motivo: {solicitud.get_motivo_display()}\n\n"
        f"Mensaje:\n{solicitud.mensaje or '(sin mensaje)'}\n"
    )
    try:
        send_mail(asunto, cuerpo, settings.DEFAULT_FROM_EMAIL, [settings.CONTACT_EMAIL])
    except Exception:  # noqa: BLE001 - el envío no debe romper la respuesta al visitante
        logger.exception("No se pudo enviar el aviso de la solicitud %s", solicitud.pk)
        return False
    return True
