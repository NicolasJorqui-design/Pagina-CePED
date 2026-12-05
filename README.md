# CePED – Sitio web institucional

Sitio web de CePED, Asociación Civil de Centros Privados de Educación a Distancia de Salta.
Desarrollado con Django 5.2 (LTS), PostgreSQL 17, Docker Compose y Bootstrap 5 incluido en el proyecto, sin depender de internet (identidad blanco y dorado).

Proyecto de Práctica Profesional II – Instituto Superior del Milagro Nº 8207 – Grupo 4 Sysmasters (comisión 2.20). Docente: Lic. Adrián Aguirre.

## Integrantes – Grupo 4 Sysmasters (comisión 2.20)

| Integrante | Rol Scrum |
|---|---|
| Maricel Escobar | Product Owner y Development Team |
| Nicolás Jorqui | Scrum Master y Development Team |
| Ricardo Emanuel Díaz | Development Team |
| Jonathan Alejandro Jasinto | Development Team |
| Alejandro Natanael Martínez | Development Team |
| José Luis Planisig | Development Team |

## Qué incluye

| App | Función |
|---|---|
| `core` | Inicio, Quiénes somos, Servicios, Preguntas frecuentes, Contacto (mapa) y base visual del sitio |
| `novedades` | Noticias y eventos (listado público, detalle y gestión para administradores) |
| `afiliacion` | Solicitud de afiliación de instituciones, gestión de solicitudes y panel de afiliados |
| `pagos` | Cuota mensual con Mercado Pago, historial del afiliado y gestión de cuotas |
| `cuentas` | Usuario propio, registro con aprobación, bloqueo por intentos fallidos (django-axes) |
| `inicio` | Panel interno de gestión y comprobación de salud (`/salud/`) |

## Requisitos

- Docker Desktop (Windows/macOS) o Docker Engine (Ubuntu). Guías en `docs/`.
- Python 3.12+ solo si se quiere ejecutar sin Docker.

## Primer uso (con Docker)

```bash
python scripts/configurar.py        # crea .env con claves aleatorias
docker compose up --build -d
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py cargar_demo   # datos de ejemplo (opcional)
```

Abrir http://localhost:8000. Panel de administración: `/admin/`. Panel interno: `/panel/`.

## Ejecución local sin Docker (SQLite)

```bash
python -m venv .venv
.venv\Scripts\activate              # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements-local.txt
set DJANGO_SETTINGS_MODULE=config.settings_local     # Linux/macOS: export ...
python manage.py migrate
python manage.py createsuperuser
python manage.py cargar_demo
python manage.py runserver
```

## Pruebas

```bash
python manage.py test               # 130 pruebas
```

## Variables de entorno principales

Ver `.env.example`. Para los pagos se necesita `MP_ACCESS_TOKEN` (credencial de Mercado Pago) y,
opcionalmente, `MP_CUOTA_MONTO`. Sin token, el sitio funciona pero no se pueden iniciar pagos.

### Probar el pago de la cuota con Mercado Pago (modo de prueba)

1. En Mercado Pago Developers, crear una aplicación (Checkout Pro, API de Preferences) y copiar el **Access Token de prueba** (Credenciales de prueba).
2. Pegarlo en `.env` como `MP_ACCESS_TOKEN=...` y reiniciar con `docker compose up -d`.
3. Crear una **cuenta de prueba compradora** (Cuentas de prueba). El pago se hace con esa cuenta, nunca con una cuenta real, y conviene hacerlo en una ventana de incógnito.
4. Ingresar al sitio como afiliado, ir a "Pagar cuota" y completar el pago con una tarjeta de prueba:
   - Mastercard `5031 7557 3453 0604` o Visa `4509 9535 6623 3704`
   - Código de seguridad `123`, vencimiento `11/30`
   - Titular `APRO` (aprueba el pago); DNI `12345678`
5. Mercado Pago no devuelve automáticamente al sitio. Para volver, abrir `/pagos/resultado/?pago_id=<id de la cuota>&payment_id=<número de operación>`. La cuota pasa a "pagada" solo si Mercado Pago confirma ese pago.

Para probar un pago rechazado, usar otro nombre de titular (por ejemplo `FUND` o `OTHE`).

## Seguridad

- Inicio de sesión protegido: 5 intentos fallidos por usuario bloquean el acceso durante 15 minutos.
- Ingreso único en `/cuentas/ingresar/`: lleva a cada usuario a su panel según su rol (afiliado → `/afiliacion/panel/`, personal → `/panel/`). Las rutas anteriores (`/afiliacion/login/` y `/novedades/admin-login/`) solo redirigen a ese ingreso. El parámetro `next` se acepta únicamente si apunta al mismo sitio.
- Las cuentas de afiliados se crean al aprobar la solicitud, con contraseña temporal aleatoria.
- La cuota se paga solo con la sesión del afiliado iniciada, y la institución sale de su perfil, no de un campo de texto.
- Una cuota solo se marca como paga si Mercado Pago confirma el pago.
- Los pagos no se borran: un afiliado con cuotas no se puede eliminar (se lo suspende) y una cuota registrada por error se **anula** desde `/pagos/gestion/` con motivo obligatorio, quién la anula, quién la autoriza y fecha. Las cuotas figuran en el administrador de Django solo para consulta.
- La documentación y las imágenes que suben las instituciones en su solicitud son privadas: solo las ve el personal administrador.
- En modo servidor (`compose.servidor.yaml`) las imágenes de novedades se guardan en un volumen y las sirve el proxy.
- `.env` y las bases de datos locales no se suben a Git.
