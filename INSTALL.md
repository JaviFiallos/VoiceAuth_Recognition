# 🚀 Guía de Instalación Completa - VoiceFace Auth

## 📋 Tabla de Contenidos

1. [Prerequisitos](#prerequisitos)
2. [Instalación por Sistema Operativo](#instalación-por-sistema-operativo)
3. [Configuración de PostgreSQL](#configuración-de-postgresql)
4. [Instalación de Dependencias Python](#instalación-de-dependencias-python)
5. [Configuración de Django](#configuración-de-django)
6. [Verificación de Instalación](#verificación-de-instalación)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisitos

### Requisitos de Hardware

- **CPU**: Intel i5 / AMD Ryzen 5 o superior
- **RAM**: 4GB mínimo (8GB recomendado)
- **Disco**: 5GB libres
- **Webcam**: Con soporte para 720p mínimo
- **Micrófono**: Cualquier micrófono funcional

### Requisitos de Software

| Software | Versión Mínima | Versión Recomendada | Propósito |
|----------|---------------|---------------------|-----------|
| **Python** | 3.8 | 3.10+ | Runtime principal |
| **PostgreSQL** | 13 | 15+ | Base de datos |
| **ffmpeg** | 4.0 | 6.0+ | Procesamiento de video |
| **Git** | 2.20 | Latest | Control de versiones |

---

## Instalación por Sistema Operativo

### 🐧 Linux (Ubuntu/Debian)

#### 1. Actualizar Sistema

```bash
sudo apt update && sudo apt upgrade -y
```

#### 2. Instalar Dependencias del Sistema

```bash
sudo apt install -y \
    python3 \
    python3-pip \
    python3-venv \
    ffmpeg \
    postgresql \
    postgresql-contrib \
    libpq-dev \
    git \
    build-essential
```

#### 3. Verificar Instalación

```bash
python3 --version  # Debe mostrar Python 3.8+
ffmpeg -version    # Debe mostrar ffmpeg 4.0+
psql --version     # Debe mostrar PostgreSQL 13+
```

---

### 🍎 macOS

#### 1. Instalar Homebrew (si no está instalado)

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

#### 2. Instalar Dependencias

```bash
brew install python@3.10 ffmpeg postgresql git
```

#### 3. Iniciar PostgreSQL

```bash
brew services start postgresql@15
```

#### 4. Verificar Instalación

```bash
python3 --version
ffmpeg -version
psql --version
```

---

### 🪟 Windows

#### 1. Instalar Python

1. Descargar desde: https://www.python.org/downloads/
2. **Importante**: Marcar "Add Python to PATH" durante instalación
3. Verificar: `python --version` en PowerShell

#### 2. Instalar ffmpeg

**Método 1: Chocolatey (Recomendado)**
```powershell
# Instalar Chocolatey primero (como Admin):
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# Instalar ffmpeg:
choco install ffmpeg -y
```

**Método 2: Manual**
1. Descargar desde: https://ffmpeg.org/download.html#build-windows
2. Extraer a `C:\ffmpeg`
3. Agregar `C:\ffmpeg\bin` al PATH del sistema

#### 3. Instalar PostgreSQL

1. Descargar desde: https://www.postgresql.org/download/windows/
2. Ejecutar instalador (versión 15+ recomendada)
3. Durante instalación:
   - Contraseña del superusuario: **Anotar bien esta contraseña**
   - Puerto: **5432** (default)
   - Locale: **Default**
4. Verificar: `psql --version` en PowerShell

#### 4. Instalar Git

Descargar desde: https://git-scm.com/download/win

---

## Configuración de PostgreSQL

### Opción A: Docker (Recomendado - Más Fácil)

#### 1. Instalar Docker

**Linux:**
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
# Cerrar sesión y volver a iniciar
```

**macOS/Windows:**
- Descargar Docker Desktop desde: https://www.docker.com/products/docker-desktop/

#### 2. Iniciar PostgreSQL con Docker Compose

```bash
cd VoiceFace_Auth
docker-compose up -d
```

El archivo `docker-compose.yml` incluido crea automáticamente:
- **Base de datos**: `voiceface_db`
- **Usuario**: `voiceface_user`
- **Contraseña**: `password123`
- **Puerto**: `5432`

#### 3. Verificar que PostgreSQL está corriendo

```bash
docker ps
# Deberías ver un contenedor llamado "voiceface_postgres"
```

---

### Opción B: PostgreSQL Local

#### Linux

```bash
# Cambiar a usuario postgres
sudo -u postgres psql

# Dentro de psql, ejecutar:
CREATE DATABASE voiceface_db;
CREATE USER voiceface_user WITH PASSWORD 'password123';
ALTER ROLE voiceface_user SET client_encoding TO 'utf8';
ALTER ROLE voiceface_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE voiceface_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE voiceface_db TO voiceface_user;

# Salir:
\q
```

#### macOS

```bash
# Iniciar PostgreSQL
brew services start postgresql@15

# Crear base de datos y usuario
psql postgres

# Dentro de psql, ejecutar los mismos comandos que Linux (arriba)
```

#### Windows

```powershell
# Abrir PowerShell como Administrador
# Conectar a PostgreSQL
psql -U postgres

# Dentro de psql, ejecutar:
CREATE DATABASE voiceface_db;
CREATE USER voiceface_user WITH PASSWORD 'password123';
ALTER ROLE voiceface_user SET client_encoding TO 'utf8';
ALTER ROLE voiceface_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE voiceface_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE voiceface_db TO voiceface_user;

# Salir:
\q
```

---

## Instalación de Dependencias Python

### 1. Clonar el Repositorio

```bash
git clone https://github.com/LUISALEXANDERQUISHPE/AI_ReconocimientoFacial.git
cd AI_ReconocimientoFacial
git checkout feature/multimodal-auth
```

### 2. Crear Entorno Virtual

**Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows:**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
# Si da error de permisos, ejecutar:
# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 3. Actualizar pip

```bash
pip install --upgrade pip
```

### 4. Instalar Dependencias

```bash
pip install -r requirements.txt
```

**⏱️ Tiempo estimado**: 10-15 minutos (descarga ~2GB)

#### Dependencias Principales Instaladas:

| Paquete | Versión | Propósito |
|---------|---------|-----------|
| `Django` | 5.0.8 | Framework web |
| `psycopg2-binary` | 2.9+ | Driver PostgreSQL |
| `tensorflow` | 2.15+ | Clasificadores ML |
| `torch` | 2.0+ | FaceNet (PyTorch) |
| `facenet-pytorch` | 2.5+ | Embeddings faciales |
| `resemblyzer` | 0.1+ | Embeddings de voz |
| `moviepy` | 1.0+ | Procesamiento de video |
| `opencv-python` | 4.8+ | Procesamiento de imágenes |
| `librosa` | 0.10+ | Procesamiento de audio |
| `noisereduce` | 3.0+ | Reducción de ruido |

### 5. Verificar Instalación de Paquetes Críticos

```bash
python -c "import tensorflow as tf; print(f'TensorFlow {tf.__version__}')"
python -c "import torch; print(f'PyTorch {torch.__version__}')"
python -c "import cv2; print(f'OpenCV {cv2.__version__}')"
python -c "from facenet_pytorch import MTCNN; print('FaceNet OK')"
python -c "from resemblyzer import VoiceEncoder; print('Resemblyzer OK')"
```

---

## Configuración de Django

### 1. Configurar Variables de Entorno (Opcional pero Recomendado)

Crear archivo `.env` en la raíz del proyecto:

```bash
# PostgreSQL
DB_NAME=voiceface_db
DB_USER=voiceface_user
DB_PASSWORD=password123
DB_HOST=localhost  # o 127.0.0.1 para Docker
DB_PORT=5432

# Django
SECRET_KEY=tu-secret-key-aqui-generar-aleatoria
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Media
MEDIA_ROOT=/path/to/project/media/
```

**Generar SECRET_KEY**:
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 2. Editar config/settings.py (si no usas .env)

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'voiceface_db',
        'USER': 'voiceface_user',
        'PASSWORD': 'password123',
        'HOST': 'localhost',  # o '127.0.0.1' para Docker
        'PORT': '5432',
    }
}
```

### 3. Ejecutar Migraciones

```bash
python manage.py makemigrations
python manage.py migrate
```

**Salida esperada**:
```
Operations to perform:
  Apply all migrations: accounts, admin, auth, contenttypes, sessions
Running migrations:
  Applying accounts.0001_initial... OK
  Applying accounts.0002_faceencoding... OK
  ... (más migraciones)
```

### 4. Crear Superusuario (Opcional)

```bash
python manage.py createsuperuser
```

Esto permite acceder al Django Admin en `/admin/`

### 5. Crear Directorios de Media

```bash
mkdir -p media/videos media/temp_login media/models media/audio media/voice_samples
```

---

## Verificación de Instalación

### Script de Verificación Automática

Crear archivo `scripts/verify_installation.py`:

```python
import sys

def check_dependencies():
    """Verificar que todas las dependencias estén instaladas"""
    
    required = {
        'django': 'Django',
        'psycopg2': 'psycopg2-binary',
        'tensorflow': 'TensorFlow',
        'torch': 'PyTorch',
        'cv2': 'opencv-python',
        'facenet_pytorch': 'facenet-pytorch',
        'resemblyzer': 'Resemblyzer',
        'moviepy.editor': 'moviepy',
        'librosa': 'librosa',
        'noisereduce': 'noisereduce'
    }
    
    missing = []
    for module, name in required.items():
        try:
            __import__(module)
            print(f"✓ {name}")
        except ImportError:
            print(f"✗ {name} - FALTA")
            missing.append(name)
    
    if missing:
        print(f"\n❌ Faltan {len(missing)} dependencias")
        print("Ejecutar: pip install " + " ".join(missing))
        return False
    
    print("\n✅ Todas las dependencias instaladas correctamente")
    return True

if __name__ == "__main__":
    success = check_dependencies()
    sys.exit(0 if success else 1)
```

Ejecutar:
```bash
python scripts/verify_installation.py
```

### Verificación Manual Paso a Paso

#### 1. PostgreSQL

```bash
# Conectar a la base de datos
psql -U voiceface_user -d voiceface_db -h localhost

# Dentro de psql:
\dt  # Listar tablas (debería mostrar tablas de Django)
\q   # Salir
```

#### 2. Django

```bash
python manage.py check
# Salida esperada: "System check identified no issues (0 silenced)."

python manage.py showmigrations
# Debería mostrar todas las migraciones con [X] (aplicadas)
```

#### 3. ffmpeg

```bash
ffmpeg -version
# Debería mostrar versión 4.0+
```

#### 4. Servidor de Desarrollo

```bash
python manage.py runserver
```

Abrir navegador en: `http://localhost:8000/`

**Debería mostrar**: Página de login de VoiceFace Auth

---

## Troubleshooting

### Problema 1: "ModuleNotFoundError: No module named 'X'"

**Causa**: Dependencia no instalada o entorno virtual no activado

**Solución**:
```bash
# Verificar que el venv está activado
which python  # Linux/Mac - debería mostrar ruta a venv/bin/python
where python  # Windows - debería mostrar ruta a venv\Scripts\python.exe

# Si no está activado:
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\Activate.ps1  # Windows

# Reinstalar dependencias
pip install -r requirements.txt
```

---

### Problema 2: "psycopg2.OperationalError: FATAL: password authentication failed"

**Causa**: Credenciales incorrectas de PostgreSQL

**Solución**:

1. Verificar contraseña en `config/settings.py`
2. Verificar que el usuario existe:
```bash
psql -U postgres
\du  # Listar usuarios
```
3. Recrear usuario si es necesario:
```sql
DROP USER IF EXISTS voiceface_user;
CREATE USER voiceface_user WITH PASSWORD 'password123';
GRANT ALL PRIVILEGES ON DATABASE voiceface_db TO voiceface_user;
```

---

### Problema 3: "django.db.utils.OperationalError: could not connect to server"

**Causa**: PostgreSQL no está corriendo

**Solución**:

**Docker**:
```bash
docker ps  # Ver si el contenedor está corriendo
docker-compose up -d  # Iniciar si no está corriendo
```

**Linux**:
```bash
sudo systemctl status postgresql
sudo systemctl start postgresql
```

**macOS**:
```bash
brew services list
brew services start postgresql@15
```

**Windows**:
```powershell
# Servicios > PostgreSQL > Iniciar
# O en PowerShell (como Admin):
net start postgresql-x64-15
```

---

### Problema 4: "FileNotFoundError: [Errno 2] No such file or directory: 'ffmpeg'"

**Causa**: ffmpeg no está en el PATH del sistema

**Solución**:

**Linux/macOS**:
```bash
which ffmpeg  # Debería mostrar ruta, ej: /usr/bin/ffmpeg
# Si no muestra nada, reinstalar:
sudo apt install ffmpeg  # Linux
brew install ffmpeg      # macOS
```

**Windows**:
1. Verificar que `ffmpeg.exe` está en `C:\ffmpeg\bin\`
2. Agregar al PATH:
   - Panel de Control > Sistema > Configuración Avanzada
   - Variables de entorno > PATH > Editar
   - Agregar `C:\ffmpeg\bin`
3. Cerrar y reabrir PowerShell
4. Verificar: `ffmpeg -version`

---

### Problema 5: "RuntimeError: CUDA out of memory" (GPU)

**Causa**: TensorFlow/PyTorch intentan usar GPU sin memoria suficiente

**Solución**:

Forzar uso de CPU (editar código):
```python
import os
os.environ['CUDA_VISIBLE_DEVICES'] = '-1'  # Deshabilitar GPU
```

O en `config/settings.py`:
```python
import tensorflow as tf
tf.config.set_visible_devices([], 'GPU')
```

---

### Problema 6: "No face detected" durante registro

**Causa**: Mala iluminación, rostro muy pequeño, o MTCNN muy estricto

**Solución**:

1. Mejorar iluminación frontal
2. Acercarse más a la cámara
3. Mirar directamente a la cámara
4. Si persiste, ajustar threshold de MTCNN en `src/recognition/detector.py`:
```python
# Línea ~50
self.min_face_size = 20  # Reducir de 40 a 20
```

---

### Problema 7: "DLL load failed" (Windows)

**Causa**: Falta Visual C++ Redistributable

**Solución**:

Descargar e instalar:
https://aka.ms/vs/17/release/vc_redist.x64.exe

---

### Problema 8: Puerto 8000 ya en uso

**Causa**: Otro proceso está usando el puerto

**Solución**:

**Opción 1**: Usar otro puerto
```bash
python manage.py runserver 8080
```

**Opción 2**: Matar proceso existente

**Linux/macOS**:
```bash
lsof -ti:8000 | xargs kill -9
```

**Windows**:
```powershell
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

---

## Instalación Completa Verificada ✅

Si todos los pasos anteriores se completaron sin errores:

1. ✅ PostgreSQL corriendo y accesible
2. ✅ Todas las dependencias Python instaladas
3. ✅ Migraciones aplicadas correctamente
4. ✅ Servidor Django iniciando sin errores
5. ✅ ffmpeg funcionando
6. ✅ Página web accesible en localhost:8000

**¡El sistema está listo para usar!**

Próximos pasos:
1. Registrar usuarios en `/register/`
2. Entrenar modelos en `/train/`
3. Autenticarse en `/`

---

## Recursos Adicionales

- **Documentación Django**: https://docs.djangoproject.com/
- **PostgreSQL Docs**: https://www.postgresql.org/docs/
- **FFmpeg Wiki**: https://trac.ffmpeg.org/wiki
- **TensorFlow Guides**: https://www.tensorflow.org/tutorials
- **PyTorch Tutorials**: https://pytorch.org/tutorials/

---

**Autor**: Sistema VoiceFace_Auth  
**Última actualización**: Diciembre 2024  
**Versión**: 2.0.0
