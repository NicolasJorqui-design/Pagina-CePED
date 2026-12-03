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

def pagar_cuota(request):
    institucion_inicial, email_inicial = _datos_iniciales_afiliado(request)
    periodo_actual = "2026-12"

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

        datos_pago = {
            "institucion": institucion,
            "email": email,
            "periodo": periodo,
            "monto": settings.MP_CUOTA_MONTO,
        }
        # Si tu modelo PagoCuota tiene campo `usuario = ForeignKey(User, null=True, blank=True)`:
        if "usuario" in [f.name for f in PagoCuota._meta.fields] and request.user.is_authenticated:
            datos_pago["usuario"] = request.user

        pago = PagoCuota.objects.create(**datos_pago)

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
            pago.preference_id = response_data.get("id", "")
            pago.save()
            return redirect(response_data["init_point"])

        pago.estado = "rechazado"
        pago.save()
        messages.error(request, "No se pudo iniciar el pago con Mercado Pago. Verificá tus credenciales.")

    return render(request, "pagos/pagar_cuota.html", contexto)

def resultado_pago(request):
    pago_id = request.GET.get("pago_id")
    resultado = request.GET.get("resultado", "")
    mp_status = request.GET.get("status", "")
    payment_id = request.GET.get("payment_id", "")

    pago = get_object_or_404(PagoCuota, pk=pago_id)
    if payment_id:
        pago.mp_payment_id = payment_id

    if mp_status == "approved" or resultado == "exito":
        pago.estado = "aprobado"
        if hasattr(pago, "fecha_pago") and not pago.fecha_pago:
            pago.fecha_pago = timezone.now()
    elif mp_status == "pending" or resultado == "pendiente":
        pago.estado = "pendiente"
    else:
        pago.estado = "rechazado"

    pago.save()
    return render(request, "pagos/resultado_pago.html", {"pago": pago})

@login_required(login_url="login_afiliado")
def mis_cuotas(request):
    perfil = PerfilAfiliado.objects.filter(usuario=request.user).first()
    if "usuario" in [f.name for f in PagoCuota._meta.fields]:
        cuotas = PagoCuota.objects.filter(usuario=request.user)
    elif perfil:
        cuotas = PagoCuota.objects.filter(institucion__iexact=perfil.institucion)
    else:
        cuotas = PagoCuota.objects.filter(email__iexact=request.user.email or "")

    return render(
        request,
        "pagos/mis_cuotas.html",
        {"perfil": perfil, "cuotas": cuotas.order_by("-id")},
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