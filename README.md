# Sitio web institucional de CePED

Sitio web de la **Asociación Civil Centros Privados de Educación a Distancia (CePED)** de Salta.
Proyecto del grupo **Sysmasters** para Práctica Profesional II (ISDEM N.º 8207), construido sobre
la plantilla que entregó el docente (Django, PostgreSQL y Docker).

## Qué hace el sistema

**Sitio público (sin iniciar sesión)**

| Historia de Usuario | Dirección | Qué muestra |
|---|---|---|
| HU01 Inicio | `/` | Misión, visión, objetivos, accesos rápidos y últimas novedades |
| HU02 Quiénes somos | `/quienes-somos/` | Historia, fines del Estatuto y estructura (Asamblea, Comisión Directiva, Revisora de Cuentas, Junta Electoral) |
| HU03 Servicios y beneficios | `/servicios/` | Servicios y beneficios para asociados |
| HU04 Noticias y eventos | `/novedades/` | Listado con filtro por tipo, paginación y detalle con la fecha del evento |
| HU05 Afiliación | `/afiliacion/` | Requisitos, proceso y formulario de solicitud con validaciones |
| HU06 Preguntas y contacto | `/contacto/` | Preguntas frecuentes desplegables, datos de contacto, mapa y formulario de consultas |

**Gestión interna (con cuenta aprobada)**

- `/panel/`: resumen de lo pendiente.
- `/novedades/gestion/`: alta, edición y ocultamiento de noticias y eventos (solo el administrador elimina).
- `/afiliacion/recibidas/`: solicitudes y consultas recibidas, con filtros y marca de «atendida».
- `/cuentas/solicitudes/` y `/admin/`: solo administrador (aprobación de cuentas, servicios y preguntas frecuentes).

Cada solicitud o consulta se guarda en la base de datos **y** se avisa por correo al correo institucional.

## Cómo instalarlo y ejecutarlo

Requisitos: Docker Desktop (Windows) o Docker Engine (Ubuntu). Las guías paso a paso están en `docs/`
(`01_WINDOWS.txt`, `02_UBUNTU.txt`). Resumen:

```
python scripts/configurar.py          # crea .env con claves propias (no se sube a Git)
docker compose up --build -d          # levanta el sitio y PostgreSQL
docker compose exec web python manage.py createsuperuser
```

Abrí http://localhost:8000. Para cargar noticias y eventos de ejemplo (reemplazá `admin` por tu usuario):

```
docker compose exec web python manage.py cargar_demo --usuario admin
```

Las migraciones se aplican al iniciar y cargan los servicios y las preguntas frecuentes iniciales.

### Ejecutarlo sin Docker (solo para desarrollar en tu computadora)

Usa SQLite y no necesita PostgreSQL. No es la configuración de entrega. En Windows (PowerShell), desde la carpeta del proyecto:

```
py -m venv venv_ceped
.\venv_ceped\Scripts\Activate.ps1
python -m pip install -r requirements-local.txt
$env:DJANGO_SETTINGS_MODULE = "config.settings_local"
python manage.py migrate
python manage.py createsuperuser
python manage.py cargar_demo --usuario TU_USUARIO
python manage.py runserver
```

Abrí http://127.0.0.1:8000. En Linux o Mac, activá el entorno con `source venv_ceped/bin/activate` y definí la variable con
`export DJANGO_SETTINGS_MODULE=config.settings_local`. La variable solo vale para esa terminal: si abrís otra, volvé a definirla.
Los datos quedan en `db_local.sqlite3` (se puede borrar para empezar de cero).

### Variables de `.env` propias del sitio

| Variable | Para qué sirve |
|---|---|
| `CONTACT_EMAIL` | Correo institucional: se muestra en el sitio y recibe los avisos |
| `DEFAULT_FROM_EMAIL` | Remitente de los avisos |
| `SITE_DIRECCION` y `SITE_TELEFONO` | Datos de contacto que se muestran (el teléfono se oculta si está vacío) |

En desarrollo el correo se imprime en el registro (`docker compose logs web`); para enviarlo de verdad
hay que configurar un servidor de correo (ver `config/settings.py`).

## Cómo ejecutar las pruebas

```
docker compose exec web python manage.py test
```

Son 64 pruebas: las 26 de la plantilla (cuentas) y las de sitio, novedades, afiliación y panel.

## Estructura del proyecto

```
config/        configuración y rutas
cuentas/       registro con aprobación, ingreso y roles (de la plantilla, sin cambios)
sitio/         páginas institucionales: inicio, quiénes somos, servicios, preguntas y contacto
novedades/     noticias y eventos: sitio público y gestión interna
afiliacion/    solicitudes de afiliación y consultas: formulario público y gestión interna
inicio/        panel interno, comprobación de salud, piezas compartidas y datos de ejemplo
templates/     pantallas (base, componentes reutilizables y una carpeta por app)
static/        estilos con la identidad de CePED y el logo
docs/          guías de la plantilla y documentación técnica del proyecto
```

## Tecnologías

Python 3.12, Django 5.2, PostgreSQL, Gunicorn, WhiteNoise, django-axes (bloqueo por intentos fallidos),
Docker Compose. HTML y CSS propios, sin dependencias externas de interfaz. El mapa usa OpenStreetMap.

## Integrantes y roles Scrum

Díaz, Emanuel · Escobar, Maricel (Product Owner) · Jasinto, Jonathan Alejandro · Jorqui, Nicolás (Scrum Master) ·
Martínez, Alejandro Natanael · Planisig, José Luis.

## Alcance y límites

- El sitio se entrega en modo local/demo; la publicación (dominio y hosting) queda fuera de la práctica.
- No incluye pasarela de pago, campus virtual ni área privada para socios.
- Los datos de ejemplo están marcados como «Ejemplo» y no deben usarse con datos reales.
