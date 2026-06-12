# CERVI-SCAN - Backend API Subsystem

Este directorio contiene el backend y el pipeline de inferencia de Machine Learning para **CERVI-SCAN**, un sistema automatizado para el diagnóstico de lesiones cervicouterinas a partir de imágenes histológicas y citológicas digitalizadas (WSI).

Desarrollado con **Django 5.0** y **Django REST Framework (DRF)**.

## 🔗 Repositorios Relacionados

- **Repositorio de Backend**: [CerviScan-Project-Back](https://github.com/JhosepSF/CerviScan-Project-Back)
- **Repositorio de Frontend asociado**: [CerviScan-Project-Front](https://github.com/JhosepSF/CerviScan-Project-Front)
- **Repositorio Principal (Monorepo)**: [CERVI-SCAN](https://github.com/JhosepSF/CERVI-SCAN) (si aplica)

---

## 🛠️ Tecnologías y Dependencias Core

- **Framework Web**: [Django 5.0](https://docs.djangoproject.com/es/5.0/) & [Django REST Framework](https://www.django-rest-framework.org/) (DRF)
- **Base de Datos**: PostgreSQL (producción) y SQLite3 (desarrollo local)
- **Procesamiento Asíncrono**: [Celery](https://docs.celeryq.dev/) con [Redis](https://redis.io/) como Broker de mensajería
- **Inteligencia Artificial / Machine Learning**:
  - **PyTorch**: Framework principal para redes neuronales
  - **Torchvision**: Carga de modelos DenseNet121
  - **CDF Classifier**: Algoritmo de clasificación de tiles y explicabilidad
- **Procesamiento de Imágenes WSI**:
  - **Tifffile**: Lectura eficiente de archivos TIFF
  - **OpenCV & Pillow**: Manipulación y escalado de imágenes histopatológicas
- **Generación de Reportes**: ReportLab y Matplotlib para la creación automatizada de informes en PDF con heatmaps clínicos
- **Seguridad y Trazabilidad**: SimpleJWT para tokens de autenticación y `django-auditlog` para auditoría clínica

---

## 📂 Estructura del Directorio

```bash
Back/
├── apps/                        # Aplicaciones modulares de Django
│   ├── cases/                   # Gestión de casos clínicos y resultados
│   │   ├── models.py            # Modelos: Case, CaseResult, CaseReview
│   │   ├── serializers.py       # Serializadores REST
│   │   └── views.py             # Controladores y endpoints de la API
│   ├── jobs/                    # Programación y estados de tareas de IA
│   │   ├── models.py            # Modelo InferenceJob
│   │   └── tasks.py             # Tareas en background de Celery (Inferencia)
│   ├── ml_pipeline/             # Pipeline de Machine Learning
│   │   ├── pipeline.py          # Lógica de segmentación, tiling e inferencia
│   │   └── models.py            # Clases del modelo (DenseNet + clasificador CDF)
│   └── users/                   # Autenticación y roles de patólogos/médicos
├── config/                      # Configuración del proyecto Django
│   ├── settings.py              # Ajustes globales, BD, seguridad y Celery
│   ├── urls.py                  # Enrutador de APIs y panel administrativo
│   └── celery.py                # Configuración del motor asíncrono
├── venv/                        # Entorno virtual de Python (autogenerado)
├── Dockerfile                   # Configuración para despliegue containerizado
├── requirements.txt             # Dependencias del sistema
├── setup_local.bat              # Script automatizado de instalación local (Windows)
└── run_local.bat                # Script automatizado para ejecutar el servidor local
```

---

## 🚀 Instalación y Configuración Local (Windows)

### Prerrequisitos
- Tener instalado **Python 3.10+** en el sistema.
- Tener **Redis** en ejecución local (si se procesarán tareas asíncronas).

### Paso 1: Configurar el Entorno
Ejecuta el script automatizado que creará el entorno virtual (`venv`), actualizará pip, instalará las dependencias y preparará los directorios de datos y logs:

```powershell
.\setup_local.bat
```

*Nota: Este script copiará automáticamente el archivo `.env.local` a `.env` si no existe.*

### Paso 2: Crear un Superusuario de Administración
Para poder ingresar al panel administrativo y gestionar casos inicialmente, ejecuta:

```powershell
call venv\Scripts\activate
python manage.py createsuperuser
```

Sigue las instrucciones en pantalla para ingresar nombre de usuario, correo y contraseña.

---

## ⚙️ Variables de Entorno (`.env`)

El archivo `.env` en la raíz de la carpeta `Back/` controla el comportamiento de la aplicación. Asegúrate de configurar los siguientes parámetros:

```bash
# Entorno Django
DEBUG=True
SECRET_KEY=clave-secreta-de-desarrollo

# Configuración de Base de Datos
# Por defecto en local utiliza db.sqlite3, modificar para producción:
DB_NAME=cerviscan_db
DB_USER=cerviscan_user
DB_PASSWORD=contrasenia_segura
DB_HOST=localhost
DB_PORT=5432

# Broker de Celery (Redis)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Rutas de procesamiento WSI
WSI_INCOMING_PATH=D:/WSI/incoming
WSI_OUTPUT_PATH=D:/WSI/output

# Configuración de Modelos y Hardware
USE_GPU=True
DEVICE=cuda
MODEL_PATH=../ml_models/densenet121_cdf.pth
TILE_SIZE=224
BATCH_SIZE=32
```

---

## 🖥️ Ejecución del Servidor

Para iniciar el servidor local de desarrollo de Django:

```powershell
.\run_local.bat
```

El servidor estará accesible en: **`http://localhost:8000`**

### Iniciar el Worker de Celery (Tareas Asíncronas)
Para habilitar el pipeline de Machine Learning en segundo plano, abre otra terminal con el entorno virtual activo y corre:

```powershell
venv\Scripts\activate
celery -A config worker --loglevel=info -P threads
```

---

## 🔌 API Endpoints Principales

| Ruta del Endpoint | Método | Descripción |
|---|---|---|
| `/api/token/` | `POST` | Obtiene los tokens JWT de acceso y refresco. |
| `/api/token/refresh/` | `POST` | Refresca el token JWT de acceso expirado. |
| `/api/v1/cases/` | `GET` / `POST` | Lista o crea casos clínicos. |
| `/api/v1/cases/{id}/` | `GET` | Detalle de un caso específico. |
| `/api/v1/cases/{id}/register_wsi/` | `POST` | Asocia una imagen digital (TIFF/TIF) a un caso. |
| `/api/v1/cases/{id}/start_inference/`| `POST` | Agenda el análisis por IA (Celery Job). |
| `/api/v1/cases/{id}/results/` | `GET` | Recupera los resultados predictivos y tiles de atención. |
| `/api/v1/cases/{id}/review/` | `POST` | Permite a un patólogo validar/corregir el resultado. |
| `/api/v1/jobs/` | `GET` | Lista todos los trabajos de análisis programados. |
| `/api/v1/jobs/{job_id}/` | `GET` | Monitorea el progreso en tiempo real del análisis. |

El panel de administración clásico de Django está disponible en **`http://localhost:8000/admin`**.
