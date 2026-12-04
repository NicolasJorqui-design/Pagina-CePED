from decimal import Decimal
import mercadopago
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from afiliacion.models import PerfilAfiliado
from cuentas.decorators import solo_personal
from .forms import AnularCuotaForm
from .models import PagoCuota

def _es_admin(user):
    return user.is_authenticated and user.is_staff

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

@login_required
def pagar_cuota(request):
    """El afiliado paga su cuota con la sesión iniciada.

    La institución sale del perfil de la sesión, nunca de un dato escrito en el
    formulario, así nadie puede generar cuotas a nombre de otra institución ni
    averiguar si una institución está asociada.
    """
    perfil = PerfilAfiliado.objects.filter(usuario=request.user).first()
    if perfil is None:
        messages.info(
            request,
            "El pago de cuotas es para instituciones afiliadas. "
            "Si querés asociar tu centro, enviá la solicitud de afiliación.",
        )
        return redirect("solicitar_afiliacion")
    if perfil.estado != "activo":
        messages.error(request, "Tu afiliación no está activa. Comunicate con CePED para regularizarla.")
        return redirect("panel_afiliado")

    periodo_actual = _periodo_actual()
    contexto = {
        "monto": settings.MP_CUOTA_MONTO,
        "perfil": perfil,
        "email_inicial": request.user.email or "",
        "periodo_actual": periodo_actual,
    }

    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        periodo = request.POST.get("periodo", periodo_actual).strip()

        contexto["email_inicial"] = email
        contexto["periodo_actual"] = periodo

        if not email:
            messages.error(request, "Completá el correo electrónico del pagador.")
            return render(request, "pagos/pagar_cuota.html", contexto)

        mes_anio = _separar_periodo(periodo)
        if mes_anio is None:
            messages.error(request, "El período debe tener el formato AAAA-MM, por ejemplo 2026-12.")
            return render(request, "pagos/pagar_cuota.html", contexto)
        mes, anio = mes_anio

        if PagoCuota.objects.filter(afiliado=perfil, mes=mes, anio=anio, estado="aprobado").exists():
            messages.info(request, "La cuota de ese período ya figura como paga.")
            return render(request, "pagos/pagar_cuota.html", contexto)

        pago = PagoCuota.objects.filter(afiliado=perfil, mes=mes, anio=anio, estado="pendiente").first()
        if pago is None:
            pago = PagoCuota.objects.create(
                afiliado=perfil,
                registrado_por=request.user,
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

@login_required
def resultado_pago(request):
    perfil = PerfilAfiliado.objects.filter(usuario=request.user).first()
    # Solo el afiliado dueño de la cuota puede abrir su resultado.
    pago = get_object_or_404(PagoCuota, pk=request.GET.get("pago_id"), afiliado=perfil)
    payment_id = request.GET.get("payment_id", "")

    # Una cuota anulada o ya aprobada no se modifica desde esta pantalla.
    if pago.estado in ("anulada", "aprobado"):
        return render(request, "pagos/resultado_pago.html", {"pago": pago, "cuota": pago})

    # El estado solo cambia si Mercado Pago lo confirma; la URL por sí sola no alcanza.
    estado_mp = _estado_verificado_en_mp(pago, payment_id)
    if estado_mp == "approved":
        pago.estado = "aprobado"
        pago.mp_payment_id = payment_id
        pago.fecha_pago = pago.fecha_pago or timezone.now()
        pago.save()
    elif estado_mp in ("rejected", "cancelled") and pago.estado == "pendiente":
        pago.estado = "rechazado" if estado_mp == "rejected" else "cancelado"
        pago.mp_payment_id = payment_id
        pago.save()
    # Si Mercado Pago no confirma nada, no se toca el estado.

    return render(request, "pagos/resultado_pago.html", {"pago": pago, "cuota": pago})

def _pago_aprobado_en_mp(pago):
    """Busca en Mercado Pago un pago aprobado con la referencia de esta cuota.

    Devuelve su número, "" si no hay ninguno, o None si no se pudo consultar.
    """
    if not settings.MP_ACCESS_TOKEN:
        return None
    try:
        respuesta = mercadopago.SDK(settings.MP_ACCESS_TOKEN).payment().search(
            {"external_reference": str(pago.pk), "status": "approved"}
        )
        resultados = respuesta.get("response", {}).get("results", [])
    except Exception:  # noqa: BLE001 - un error de red no debe romper la pantalla
        return None
    for dato in resultados:
        if str(dato.get("external_reference", "")) == str(pago.pk) and dato.get("status") == "approved":
            return str(dato.get("id", ""))
    return ""

@login_required
@require_http_methods(["POST"])
def actualizar_estado_cuota(request, pk):
    """El afiliado vuelve a preguntarle a Mercado Pago por una cuota pendiente.

    Sirve cuando pagó y cerró la pestaña antes de volver al sitio. El estado solo
    cambia si Mercado Pago confirma el pago con la referencia de esta cuota.
    """
    perfil = PerfilAfiliado.objects.filter(usuario=request.user).first()
    if perfil is None:
        raise Http404
    pago = get_object_or_404(PagoCuota, pk=pk, afiliado=perfil)
    if pago.estado != "pendiente":
        messages.info(request, "Solo se puede actualizar una cuota pendiente.")
        return redirect("mis_cuotas")

    payment_id = _pago_aprobado_en_mp(pago)
    if payment_id == "":
        messages.info(request, "Mercado Pago todavía no registra un pago aprobado para esta cuota.")
    elif payment_id and _estado_verificado_en_mp(pago, payment_id) == "approved":
        pago.estado = "aprobado"
        pago.mp_payment_id = payment_id
        pago.fecha_pago = pago.fecha_pago or timezone.now()
        pago.save()
        messages.success(request, "Encontramos tu pago: la cuota figura como paga.")
    else:
        messages.error(request, "No pudimos consultar a Mercado Pago. Probá de nuevo en unos minutos.")
    return redirect("mis_cuotas")

@login_required
def mis_cuotas(request):
    perfil = PerfilAfiliado.objects.filter(usuario=request.user).first()
    cuotas = PagoCuota.objects.filter(afiliado=perfil) if perfil else PagoCuota.objects.none()

    return render(
        request,
        "pagos/mis_cuotas.html",
        {"perfil": perfil, "cuotas": cuotas},
    )

@solo_personal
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


@solo_personal
@require_http_methods(["GET", "POST"])
def anular_cuota(request, pk):
    """Anulación lógica de una cuota: nunca se borra, queda el motivo, quién y cuándo."""
    cuota = get_object_or_404(PagoCuota.objects.select_related("afiliado"), pk=pk)
    if not cuota.se_puede_anular:
        messages.error(request, "Solo se pueden anular cuotas pendientes o aprobadas.")
        return redirect("gestion_cuotas")

    form = AnularCuotaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        cuota.anular(
            motivo=form.cleaned_data["motivo"],
            anulado_por=request.user,
            autorizado_por=form.cleaned_data["autorizado_por"],
        )
        messages.success(request, f"Cuota de {cuota.afiliado.institucion} anulada. El registro se conserva.")
        return redirect("gestion_cuotas")
    return render(request, "pagos/anular_cuota.html", {"cuota": cuota, "form": form})
