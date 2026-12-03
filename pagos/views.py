from decimal import Decimal
import mercadopago
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from afiliacion.models import PerfilAfiliado
from .models import PagoCuota

def _es_admin(user):
    return user.is_authenticated and user.is_staff

def _datos_iniciales_afiliado(request):
    institucion_inicial = ""
    email_inicial = ""

    if request.user.is_authenticated:
        email_inicial = request.user.email or ""
        perfil = PerfilAfiliado.objects.filter(usuario=request.user).first()
        if perfil:
            institucion_inicial = perfil.institucion

    return institucion_inicial, email_inicial

def _periodo_actual():
    hoy = timezone.localdate()
    return f"{hoy.year}-{hoy.month:02d}"

def _separar_periodo(periodo):
    """Convierte 'AAAA-MM' en (mes, año); devuelve None si no es válido."""
    try:
        anio, mes = periodo.split("-")
        anio, mes = int(anio), int(mes)
    except (ValueError, AttributeError):
        return None
    return (mes, anio) if 1 <= mes <= 12 and 2000 <= anio <= 2100 else None

def pagar_cuota(request):
    institucion_inicial, email_inicial = _datos_iniciales_afiliado(request)
    periodo_actual = _periodo_actual()

    contexto = {
        "monto": settings.MP_CUOTA_MONTO,
        "institucion_inicial": institucion_inicial,
        "email_inicial": email_inicial,
        "periodo_actual": periodo_actual,
    }

    if request.method == "POST":
        institucion = request.POST.get("institucion", "").strip()
        email = request.POST.get("email", "").strip()
        periodo = request.POST.get("periodo", periodo_actual).strip()

        contexto["institucion_inicial"] = institucion
        contexto["email_inicial"] = email
        contexto["periodo_actual"] = periodo

        if not institucion or not email:
            messages.error(request, "Completá el nombre de la institución y el correo electrónico.")
            return render(request, "pagos/pagar_cuota.html", contexto)

        mes_anio = _separar_periodo(periodo)
        if mes_anio is None:
            messages.error(request, "El período debe tener el formato AAAA-MM, por ejemplo 2026-12.")
            return render(request, "pagos/pagar_cuota.html", contexto)
        mes, anio = mes_anio

        afiliado = PerfilAfiliado.objects.filter(institucion__iexact=institucion).first()
        if afiliado is None:
            messages.error(
                request,
                "No encontramos una institución asociada con ese nombre. "
                "Si todavía no está asociada, enviá primero la solicitud de afiliación.",
            )
            return render(request, "pagos/pagar_cuota.html", contexto)

        if PagoCuota.objects.filter(afiliado=afiliado, mes=mes, anio=anio, estado="aprobado").exists():
            messages.info(request, "La cuota de ese período ya figura como paga.")
            return render(request, "pagos/pagar_cuota.html", contexto)

        pago = PagoCuota.objects.filter(afiliado=afiliado, mes=mes, anio=anio, estado="pendiente").first()
        if pago is None:
            pago = PagoCuota.objects.create(
                afiliado=afiliado,
                registrado_por=request.user if request.user.is_authenticated else None,
                mes=mes,
                anio=anio,
                monto=Decimal(str(settings.MP_CUOTA_MONTO)),
            )

        sdk = mercadopago.SDK(settings.MP_ACCESS_TOKEN)
        base_url = request.build_absolute_uri("/")[:-1]

        preference_data = {
            "items": [
                {
                    "title": f"Cuota Mensual CePED ({periodo})",
                    "quantity": 1,
                    "currency_id": "ARS",
                    "unit_price": float(settings.MP_CUOTA_MONTO),
                }
            ],
            "payer": {
                "email": email,
            },
            "external_reference": str(pago.id),
            "back_urls": {
                "success": f"{base_url}/pagos/resultado/?pago_id={pago.id}&resultado=exito",
                "failure": f"{base_url}/pagos/resultado/?pago_id={pago.id}&resultado=error",
                "pending": f"{base_url}/pagos/resultado/?pago_id={pago.id}&resultado=pendiente",
            },
        }

        preference_response = sdk.preference().create(preference_data)
        response_data = preference_response.get("response", {})

        if "init_point" in response_data:
            pago.mp_preference_id = response_data.get("id", "")
            pago.save()
            return redirect(response_data["init_point"])

        pago.estado = "rechazado"
        pago.save()
        messages.error(request, "No se pudo iniciar el pago con Mercado Pago. Verificá tus credenciales.")

    return render(request, "pagos/pagar_cuota.html", contexto)

def _estado_verificado_en_mp(pago, payment_id):
    """Consulta a Mercado Pago el estado real del pago; devuelve None si no se puede verificar."""
    if not (payment_id and settings.MP_ACCESS_TOKEN):
        return None
    try:
        respuesta = mercadopago.SDK(settings.MP_ACCESS_TOKEN).payment().get(payment_id)
        datos = respuesta.get("response", {})
    except Exception:  # noqa: BLE001 - un error de red no debe romper la pantalla
        return None
    if str(datos.get("external_reference", "")) != str(pago.pk):
        return None
    return datos.get("status")

def resultado_pago(request):
    pago = get_object_or_404(PagoCuota, pk=request.GET.get("pago_id"))
    payment_id = request.GET.get("payment_id", "")

    # El estado "aprobado" solo se acepta si Mercado Pago lo confirma;
    # la URL de retorno por sí sola no alcanza para marcar una cuota como paga.
    estado_mp = _estado_verificado_en_mp(pago, payment_id)
    if estado_mp == "approved":
        pago.estado = "aprobado"
        pago.mp_payment_id = payment_id
        pago.fecha_pago = pago.fecha_pago or timezone.now()
    elif estado_mp in ("rejected", "cancelled"):
        pago.estado = "rechazado" if estado_mp == "rejected" else "cancelado"
        pago.mp_payment_id = payment_id
    elif pago.estado != "aprobado":
        pago.estado = "pendiente"  # a la espera de la confirmación de Mercado Pago
    pago.save()
    return render(request, "pagos/resultado_pago.html", {"pago": pago, "cuota": pago})

@login_required(login_url="login_afiliado")
def mis_cuotas(request):
    perfil = PerfilAfiliado.objects.filter(usuario=request.user).first()
    cuotas = PagoCuota.objects.filter(afiliado=perfil) if perfil else PagoCuota.objects.none()

    return render(
        request,
        "pagos/mis_cuotas.html",
        {"perfil": perfil, "cuotas": cuotas},
    )

@user_passes_test(_es_admin, login_url="login_admin")
def gestion_cuotas(request):
    cuotas = PagoCuota.objects.select_related("afiliado", "afiliado__usuario").all()

    estado = request.GET.get("estado", "").strip()
    mes = request.GET.get("mes", "").strip()
    anio = request.GET.get("anio", "").strip()
    institucion = request.GET.get("institucion", "").strip()

    if estado:
        cuotas = cuotas.filter(estado=estado)
    if mes.isdigit():
        cuotas = cuotas.filter(mes=int(mes))
    if anio.isdigit():
        cuotas = cuotas.filter(anio=int(anio))
    if institucion:
        cuotas = cuotas.filter(afiliado__institucion__icontains=institucion)

    total_aprobado = sum(
        (c.monto for c in cuotas if c.estado == "aprobado"),
        Decimal("0.00"),
    )

    return render(
        request,
        "pagos/gestion_cuotas.html",
        {
            "cuotas": cuotas,
            "estado_filtro": estado,
            "mes_filtro": mes,
            "anio_filtro": anio,
            "institucion_filtro": institucion,
            "total_aprobado": total_aprobado,
            "estados_choices": PagoCuota.ESTADOS_PAGO,
            "meses_choices": PagoCuota.MESES_CHOICES,
        },
    )