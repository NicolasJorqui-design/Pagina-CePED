# CePED – Sitio web institucional

Sitio web de CePED, Asociación Civil de Centros Privados de Educación a Distancia de Salta.
Desarrollado con Django 5.2 (LTS), PostgreSQL 17, Docker Compose y Bootstrap 5 incluido en el proyecto, sin depender de internet (identidad blanco y dorado).

Proyecto de Práctica Profesional II – ISDM Nº 8207 – Grupo 4 Sysmasters (comisión 2.20).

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
python manage.py test               # 89 pruebas
```

## Variables de entorno principales

Ver `.env.example`. Para los pagos se necesita `MP_ACCESS_TOKEN` (credencial de Mercado Pago) y,
opcionalmente, `MP_CUOTA_MONTO`. Sin token, el sitio funciona pero no se pueden iniciar pagos.

## Seguridad

- Inicio de sesión protegido: 5 intentos fallidos por usuario bloquean el acceso durante 15 minutos.
- Las cuentas de afiliados se crean al aprobar la solicitud, con contraseña temporal aleatoria.
- Una cuota solo se marca como paga si Mercado Pago confirma el pago.
- La documentación y las imágenes que suben las instituciones en su solicitud son privadas: solo las ve el personal administrador.
- En modo servidor (`compose.servidor.yaml`) las imágenes de novedades se guardan en un volumen y las sirve el proxy.
- `.env` y las bases de datos locales no se suben a Git.
