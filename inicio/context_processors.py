from django.conf import settings


def organizacion(request):
    return {
        "organizacion_nombre": settings.SITE_NAME,
        "contacto_email": settings.CONTACT_EMAIL,
        "contacto_direccion": settings.SITE_DIRECCION,
        "contacto_telefono": settings.SITE_TELEFONO,
    }
