# 🎯 Plan de Implementación: Migración a Autenticación Multimodal (Video + Voz) con PostgreSQL

**Proyecto:** VoiceFace Authentication System  
**Fecha de inicio:** 5 de diciembre de 2025  
**Duración estimada:** 16-24 días (3-4 semanas a tiempo completo)  
**Estado:** Planificación completada - Pendiente de implementación

---

## 📊 Estado Actual del Proyecto

### Sistema Existente (Reconocimiento Facial Estático)

**Arquitectura Actual:**
- **Frontend:** HTML5 + JavaScript + WebRTC (captura frames individuales de webcam)
- **Backend:** Django 5.2.8 + Python 3.x
- **Base de Datos:** MongoDB Atlas (NoSQL en la nube)
- **ML/CV:** OpenCV (Haarcascade) + Feature extraction custom (grid 8x8) + TensorFlow/Keras
- **Autenticación:** Solo reconocimiento facial con imágenes estáticas

**Flujo de Trabajo Actual:**

1. **Registro:**
   - Usuario captura 15-30 frames individuales desde webcam
   - Backend extrae características faciales custom (divide imagen en regiones 8x8, calcula estadísticas)
   - Genera 128 floats por frame (encoding facial)
   - Guarda ~400-600 encodings en MongoDB (colección `face_encodings`)
   - Guarda 6 imágenes de muestra en disco (`media/samples/`)

2. **Entrenamiento:**
   - Carga todos los encodings desde MongoDB
   - Entrena red neuronal TensorFlow (Dense layers: 256→128→64→N clases)
   - Guarda modelo `.h5` y mapeo de clases `.npy` en disco
   - Metadata del modelo en MongoDB (colección `model_trainings`)

3. **Autenticación:**
   - Usuario presenta rostro a la cámara (frame único)
   - Backend detecta rostro, extrae encoding de 128 floats
   - Modelo predice identidad con probabilidades
   - Si confianza > 90%, autentica y crea sesión Django
   - Registra evento en MongoDB (colección `recognition_logs`)

**Colecciones MongoDB Existentes:**
- `persons`: Metadata de usuarios (nombre, email, departamento)
- `face_encodings`: Arrays de encodings faciales (400-600 por persona)
- `model_trainings`: Historial de entrenamientos y rutas a modelos
- `recognition_logs`: Logs de accesos y eventos de autenticación

**Fortalezas:**
- ✅ Sistema funcional y operativo
- ✅ Arquitectura modular bien organizada (`src/recognition/`, `src/api/`, `src/accounts/`)
- ✅ Interfaz web completa y responsive
- ✅ Accuracy ~99-100% en training con dataset propio

**Debilidades y Limitaciones:**
- ❌ **Seguridad vulnerable:** Solo rostro, puede ser engañado con foto estática
- ❌ **Feature extraction básica:** Grid 8x8 es método obsoleto, sensible a iluminación
- ❌ **MongoDB:** Dificulta integración con Django ORM, sin relaciones formales
- ❌ **Sin verificación de vida:** No detecta si es persona real o foto/video pregrabado
- ❌ **Unimodal:** Una sola modalidad biométrica es insuficiente para seguridad robusta

---

## 🎯 Objetivo del Plan: Transformación Multimodal

### Sistema Objetivo (Autenticación por Video + Voz)

**Visión General:**
Migrar de un sistema de autenticación facial estática con MongoDB a un sistema multimodal robusto que utiliza **video completo** (rostro + voz) con almacenamiento relacional en PostgreSQL/SQLite, implementando **Transfer Learning** con modelos pre-entrenados de última generación.

**Cambios Fundamentales:**

| Aspecto | Antes (Actual) | Después (Objetivo) |
|---------|----------------|-------------------|
| **Captura** | Frames individuales | Video continuo 5-10 segundos |
| **Modalidades** | Solo rostro | Rostro + Voz (multimodal) |
| **Feature Extraction** | Custom 8x8 grid (128 floats) | FaceNet pre-entrenado (512 floats) |
| **Audio** | No existe | Resemblyzer pre-entrenado (256 floats) |
| **Base de Datos** | MongoDB (NoSQL) | PostgreSQL/SQLite (Relacional) |
| **ORM** | PyMongo (manual) | Django ORM (nativo) |
| **Detección Facial** | Haarcascade (básico) | MTCNN (robusto, con alineación) |
| **Preprocesamiento** | Mínimo | Extensivo (reducción ruido, VAD, normalización) |
| **Clasificadores** | 1 modelo (rostro) | 2 modelos (rostro + voz) + fusión |
| **Seguridad** | Vulnerable a spoofing | Resistente (requiere rostro Y voz coincidentes) |

**Justificación Académica:**

El plan cumple con los requisitos del profesor de la siguiente manera:

1. **"Crear dataset propio"** → ✅ Capturamos videos in-situ con la aplicación web
   - No usamos datasets de internet (CelebA, VoxCeleb, etc.)
   - Cada video grabado es único y generado por el sistema

2. **"Entrenar modelo propio"** → ✅ Implementamos Transfer Learning correctamente
   - FaceNet y Resemblyzer son **extractores de características** (equivalente a HOG, SIFT, PCA en CV tradicional)
   - El trabajo de Machine Learning real: Entrenar **clasificadores propios** (TensorFlow/Keras) usando esos embeddings
   - Analogía: Es como usar PCA para reducir dimensionalidad, luego entrenar un SVM propio (nadie dice que no entrenaste el SVM)
   - Nuestro aporte: Arquitectura de clasificadores, preprocesamiento de datos, fusión multimodal

3. **"No usar modelo pre-entrenado completo"** → ✅ Solo usamos feature extractors
   - Los modelos pre-entrenados NO clasifican personas (no saben quién es "Edison Fiallos")
   - Solo convierten imágenes/audio en vectores numéricos
   - Nuestros clasificadores TensorFlow aprenden a reconocer a nuestras personas específicas

**Beneficios de la Migración:**

1. **Seguridad mejorada:** Doble factor biométrico dificulta suplantación
2. **Precisión superior:** FaceNet tiene accuracy >99% en LFW benchmark (mejor que custom 8x8)
3. **Robustez:** MTCNN detecta rostros en condiciones difíciles (ángulos, iluminación)
4. **Escalabilidad:** Django ORM facilita queries complejas y relaciones
5. **Mantenibilidad:** Código más limpio con modelos Django nativos
6. **Profesionalismo:** Stack tecnológico moderno y estándar de la industria
7. **Detección de vida pasiva:** El análisis de voz ayuda a verificar que es una persona real

---

## 🏗️ Arquitectura Objetivo Detallada

### Stack Tecnológico Completo

```
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (Browser)                            │
│  • HTML5 + JavaScript + Bootstrap 5                             │
│  • MediaRecorder API (captura video + audio simultáneo)         │
│  • Validaciones: Duración 5-10s, tamaño max 50MB               │
└────────────────────────┬────────────────────────────────────────┘
                         │ POST multipart/form-data
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DJANGO BACKEND                                │
│  • Framework: Django 5.2.8                                      │
│  • Views: src/api/views.py (REST APIs)                          │
│  • Models: src/accounts/models.py (Django ORM)                  │
│  • Database: PostgreSQL o SQLite                                │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              VIDEO PROCESSING PIPELINE                           │
│                                                                  │
│  1. VIDEO INPUT (mp4/webm)                                      │
│     └─> MoviePy: Separar streams                                │
│         ├─> VISUAL STREAM (frames)                              │
│         └─> AUDIO STREAM (wav)                                  │
│                                                                  │
│  2. VISUAL PROCESSING                                            │
│     ├─> Extracción: 1 frame cada 0.5s (20 frames de 10s video) │
│     ├─> Detección: MTCNN (rostros + landmarks)                  │
│     ├─> Alineación: Rotar para ojos horizontales                │
│     ├─> Resize: 160x160 (input de FaceNet)                      │
│     └─> Embedding: FaceNet → Vector 512 floats                  │
│         • InceptionResnetV1 pre-entrenado (VGGFace2)            │
│         • PyTorch                                                │
│                                                                  │
│  3. AUDIO PROCESSING                                             │
│     ├─> Limpieza: noisereduce (quitar ruido de fondo)           │
│     ├─> VAD: Voice Activity Detection (eliminar silencios)      │
│     ├─> Normalización: Volumen y frecuencia (16kHz)             │
│     ├─> Validación: SNR > 10dB, duración > 2s                   │
│     └─> Embedding: Resemblyzer → Vector 256 floats              │
│         • LSTM pre-entrenado para speaker verification           │
│                                                                  │
│  4. STORAGE (PostgreSQL/SQLite via Django ORM)                   │
│     ├─> Person (id, name, email, department)                    │
│     ├─> FaceEncoding (id, person_id, embedding_json, quality)   │
│     ├─> VoiceEncoding (id, person_id, embedding_json, duration) │
│     └─> VideoSample (id, person_id, video_path, metadata)       │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              MACHINE LEARNING LAYER                              │
│                                                                  │
│  TRAINING PHASE:                                                │
│  ├─> Clasificador Facial (TensorFlow/Keras)                     │
│  │   • Input: 512 floats (FaceNet embeddings)                   │
│  │   • Arquitectura: Dense(1024) → Dense(512) → Dense(256)      │
│  │                   → Dense(num_classes, softmax)              │
│  │   • Entrenamiento: Adam optimizer, categorical crossentropy  │
│  │   • Output: modelo_face_{timestamp}.h5                       │
│  │                                                              │
│  └─> Clasificador de Voz (TensorFlow/Keras)                     │
│      • Input: 256 floats (Resemblyzer embeddings)               │
│      • Arquitectura: Dense(512) → Dense(256) → Dense(128)       │
│                      → Dense(num_classes, softmax)              │
│      • Output: modelo_voice_{timestamp}.h5                      │
│                                                                  │
│  INFERENCE PHASE:                                               │
│  ├─> Predicción Facial: face_model.predict() → (name, conf_f)  │
│  ├─> Predicción Voz: voice_model.predict() → (name, conf_v)    │
│  └─> Fusión Multimodal (Fusion Layer):                          │
│      • Si name_f == name_v:                                     │
│        confidence_final = 0.6 × conf_f + 0.4 × conf_v           │
│        AUTHENTICATE if confidence_final > 0.85                  │
│      • Si name_f != name_v:                                     │
│        REJECT (posible ataque de suplantación)                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📋 Fases de Implementación

### Fase 1: Análisis y Preparación (1-2 días)

**Objetivo:** Documentar estado actual y crear entorno de desarrollo paralelo sin romper el sistema existente.

**Tareas:**

1. **Auditoría del Sistema Actual**
   - Exportar todas las colecciones MongoDB a JSON como backup
   - Contar personas registradas y encodings totales
   - Listar archivos en `media/models/` y `media/samples/`
   - Documentar versiones exactas: `pip freeze > requirements_backup.txt`

2. **Control de Versiones**
   - Crear branch de git: `git checkout -b feature/multimodal-auth`
   - Asegurar que `main` queda intacto como fallback
   - Commit inicial con estado actual

3. **Diseño de Arquitectura Objetivo**
   - Diagramar esquema relacional (6 tablas principales)
   - Definir flujos de datos (registro, entrenamiento, login)
   - Documentar decisiones técnicas (PostgreSQL vs SQLite, fusión temprana vs tardía)
   - Definir umbrales: Rostro > 85%, Voz > 80%, Fusión > 85%

**Entregables:**
- Carpeta `backups/` con JSONs de MongoDB
- Branch `feature/multimodal-auth` creado
- Documento `docs/estado_actual.md`
- Documento `docs/arquitectura_objetivo.md`

---

### Fase 2: Configuración del Entorno (0.5-1 día)

**Objetivo:** Instalar dependencias de video/audio y configurar base de datos relacional.

**Tareas:**

1. **Actualizar Dependencias**
   - Crear `requirements_new.txt` con librerías adicionales:
     - Video: `moviepy`, `ffmpeg-python`
     - Audio: `librosa`, `soundfile`, `noisereduce`, `pydub`, `resemblyzer`
     - Face: `torch`, `torchvision`, `facenet-pytorch`
     - DB: `psycopg2-binary` (PostgreSQL) o mantener `sqlite3`
   - **Remover:** `pymongo` (ya no necesario)

2. **Instalar en Entorno Virtual**
   - Crear nuevo venv o actualizar existente
   - Instalar todas las dependencias
   - Verificar compatibilidad (PyTorch + TensorFlow pueden coexistir)

3. **Configurar Base de Datos**
   - **Opción A (PostgreSQL):**
     - Instalar: `sudo apt install postgresql`
     - Crear DB: `createdb voiceface_db`
     - Crear usuario con permisos
   - **Opción B (SQLite):**
     - No requiere instalación (viene con Python)
     - Solo definir ruta en settings

4. **Actualizar `config/settings.py`**
   - Modificar sección `DATABASES` para PostgreSQL/SQLite
   - **Eliminar** sección `MONGODB_SETTINGS`
   - Configurar nuevos directorios media: `videos/`, `audio/`, `voice_samples/`

5. **Crear Estructura de Carpetas**
   - `media/videos/` para videos originales
   - `media/audio/` para audio extraído
   - `media/voice_samples/` para muestras procesadas
   - Mantener `media/models/` y `media/samples/` existentes

**Entregables:**
- `requirements_new.txt` funcional
- Base de datos PostgreSQL/SQLite creada
- `config/settings.py` sin referencias a MongoDB
- Estructura de carpetas `media/` ampliada
- Script `scripts/test_dependencies.py` que verifica todas las importaciones

---

### Fase 3: Migración de la Capa de Datos (2-3 días)

**Objetivo:** Reemplazar MongoDB con Django ORM y modelos relacionales.

**Tareas:**

1. **Definir Modelos Django**
   - Modificar `src/accounts/models.py` (actualmente vacío):
     - `Person`: name, email, department, is_active, timestamps
     - `FaceEncoding`: FK a Person, embedding (JSONField con 512 floats), quality_score, metadata
     - `VoiceEncoding`: FK a Person, embedding (JSONField con 256 floats), duration, sample_rate
     - `VideoSample`: FK a Person, video_path, duration, fps, resolution, timestamp
     - `ModelTraining`: training_date, model_file, classes_file, accuracy, is_active, modality
     - `RecognitionLog`: FK a Person, confidence_face, confidence_voice, timestamp, success

2. **Decisión Crítica: Almacenamiento de Arrays**
   - **Recomendado:** `JSONField` para embeddings (compatible con SQLite y PostgreSQL)
   - Alternativa PostgreSQL: `ArrayField(FloatField())`
   - Agregar métodos helper: `to_numpy()`, `from_numpy()`

3. **Crear Migraciones**
   - Ejecutar: `python manage.py makemigrations`
   - Revisar archivos generados en `src/accounts/migrations/`
   - Aplicar: `python manage.py migrate`
   - Verificar tablas creadas: `python manage.py dbshell`

4. **Configurar Django Admin**
   - Modificar `src/accounts/admin.py`
   - Registrar todos los modelos para gestión visual

5. **Eliminar Código MongoDB**
   - **ELIMINAR:** `src/core/mongodb.py` (MongoDBManager completo)
   - Identificar archivos que lo importan:
     - `src/api/views.py`
     - `src/accounts/views.py`
     - `src/recognition/trainer.py`
     - `src/recognition/recognizer.py`
   - Marcar para refactorización en próximas fases

6. **Refactorizar Serializers**
   - Actualizar `src/accounts/serializers.py`
   - Cambiar de: MongoDB docs ↔ JSON
   - A: Django Model instances ↔ JSON

**Entregables:**
- `src/accounts/models.py` completamente definido
- Tablas creadas en base de datos
- Django Admin funcional
- `src/core/mongodb.py` eliminado
- Lista de archivos pendientes de refactorización

---

### Fase 4: Implementación de Captura de Video (2-3 días)

**Objetivo:** Cambiar de captura de frames individuales a grabación de video continuo con audio.

**Tareas:**

1. **Actualizar Frontend - Registro**
   - Modificar `templates/register.html`:
     - Cambiar UI: De "Capturar frame" a "Iniciar Grabación"
     - Agregar contador de tiempo (5-10 segundos)
     - Mostrar instrucciones: "Mueve tu cabeza lentamente y di: Mi nombre es [X] y autorizo el acceso"
   - Modificar `static/js/register.js`:
     - Usar `MediaRecorder API` en lugar de `canvas.toDataURL()`
     - Configurar: `{video: true, audio: true}`
     - Limitar duración: 10 segundos máximo
     - Convertir `Blob` a `FormData` para envío

2. **Actualizar Frontend - Login**
   - Modificar `templates/login.html`:
     - Video más corto: 3-5 segundos
     - Instrucciones: "Mira a la cámara y di: Quiero ingresar"
   - Modificar `static/js/login.js`:
     - Grabación corta y envío inmediato

3. **Crear Endpoint de Upload**
   - Nueva vista en `src/api/views.py`: `api_upload_video_registration`
   - Método: POST
   - Recibe: Video como `multipart/form-data` o Base64
   - Validaciones:
     - Extensión válida (.webm, .mp4, .mkv)
     - Tamaño < 50MB
     - Duración entre 3-15 segundos
   - Guardar en: `media/videos/{person_name}_{timestamp}.webm`
   - Responder: `{success: true, video_id: "abc123"}`

4. **Actualizar Rutas**
   - Modificar `src/api/urls.py`
   - Agregar: `path('upload-video/', api_upload_video_registration)`

**Entregables:**
- Templates HTML actualizados con UI de grabación
- JavaScript con lógica de `MediaRecorder`
- Endpoint de upload funcional con validaciones
- Experiencia de usuario probada en navegador

---

### Fase 5: Procesamiento Multimodal (3-4 días) ✅ COMPLETADA

**Objetivo:** Implementar pipeline completo de separación y procesamiento de video/audio.

**Estado:** ✅ Completada - Ver `docs/fase5_completada.md` para documentación completa

**Tareas:**

1. **Crear Procesador de Video**
   - Nuevo archivo: `src/recognition/video_processor.py`
   - Clase `VideoProcessor` con método `process_video(video_path)`:
     - Usar MoviePy para separar streams
     - Extraer audio: `video.audio.write_audiofile()`
     - Extraer frames: Iterar con `video.iter_frames(fps=2)` → 1 frame cada 0.5s
     - Guardar frames: `media/frames/{person}_{timestamp}/frame_001.jpg`
     - Retornar: `{audio_path, frame_paths, duration, fps}`

2. **Mejorar Detección Facial**
   - Modificar `src/recognition/detector.py`:
     - Reemplazar Haarcascade con MTCNN de `facenet_pytorch`
     - MTCNN detecta + alinea rostros automáticamente
     - Método `detect_and_align_faces(frame)` → Lista de rostros alineados 160x160

3. **Implementar Embeddings Faciales con FaceNet**
   - Modificar `src/recognition/encoder.py`:
     - Nuevo método `extract_face_embedding(face_image)`:
     - Cargar modelo: `InceptionResnetV1(pretrained='vggface2').eval()`
     - Preprocesar: Convertir a tensor PyTorch, normalizar
     - Generar embedding: `model(face_tensor).detach().numpy()`
     - Retornar: Vector de 512 floats (en lugar de 128)

4. **Crear Procesador de Audio**
   - Nuevo archivo: `src/recognition/audio_processor.py`
   - Clase `AudioProcessor`:
     - Método `clean_audio(audio_path)`:
       - Cargar: `librosa.load(audio_path, sr=16000)`
       - Reducir ruido: `noisereduce.reduce_noise()`
       - VAD: Eliminar silencios con `librosa.effects.trim()`
       - Normalizar volumen
       - Guardar: `media/audio/{person}_clean.wav`
     - Método `extract_voice_embedding(audio_path)`:
       - Preprocesar: `resemblyzer.preprocess_wav()`
       - Extraer: `VoiceEncoder().embed_utterance(wav)`
       - Retornar: Vector de 256 floats
     - Método `validate_audio_quality(audio)`:
       - Calcular SNR, duración
       - Retornar score de calidad

5. **Orquestar Pipeline Completo**
   - Modificar `src/recognition/pipeline.py`:
     - Clase `MultimodalPipeline` reemplaza `FaceRecognitionPipeline`
     - Método `process_registration_video(video_path, person_name)`:
       1. Separar video → frames + audio
       2. Por cada frame: detectar rostros → embeddings faciales
       3. Limpiar audio → embedding de voz
       4. Guardar todo en BD usando Django ORM:
          - Crear `Person`
          - Crear múltiples `FaceEncoding` (una por frame)
          - Crear `VoiceEncoding`
          - Crear `VideoSample`
     - Método `process_login_video(video_path)`:
       - Procesar solo primer rostro de varios frames
       - Extraer embedding de voz
       - Retornar: `{face_embeddings: List, voice_embedding: np.array}`

**Entregables:**
- `src/recognition/video_processor.py` implementado
- `src/recognition/detector.py` actualizado con MTCNN
- `src/recognition/encoder.py` actualizado con FaceNet
- `src/recognition/audio_processor.py` implementado
- `src/recognition/pipeline.py` refactorizado completamente
- Pipeline probado end-to-end con video de ejemplo

---

### Fase 6: Entrenamiento de Clasificadores (2-3 días)

**Objetivo:** Entrenar dos clasificadores separados (rostro y voz) usando embeddings como features.

**Tareas:**

1. **Refactorizar Trainer**
   - Modificar `src/recognition/trainer.py`:
     - Clase `ModelTrainer` ahora soporta múltiples modalidades
     - Método `train_face_classifier()`:
       - Cargar embeddings faciales: `FaceEncoding.objects.all()`
       - Convertir JSON → NumPy: X = array(N, 512)
       - Labels: y = nombres de personas
       - Label encoding + one-hot
       - Construir modelo TensorFlow:
         - Input(512) → Dense(1024, relu) → BatchNorm → Dropout
         - Dense(512, relu) → BatchNorm → Dropout
         - Dense(256, relu) → Dropout
         - Dense(num_classes, softmax)
       - Entrenar: `model.fit()` con EarlyStopping
       - Guardar: `media/models/face_classifier_{timestamp}.h5`
       - Guardar classes: `media/models/face_classes_{timestamp}.npy`
     - Método `train_voice_classifier()`:
       - Similar pero con embeddings de 256 floats
       - Arquitectura más pequeña: 512 → 256 → 128 → num_classes
       - Guardar: `media/models/voice_classifier_{timestamp}.h5`

2. **Actualizar Vista de Entrenamiento**
   - Modificar `src/accounts/views.py` → `train_model_view()`:
     - Agregar parámetro `modality` en request
     - Opciones: 'face', 'voice', 'both'
     - Llamar métodos correspondientes del trainer
   - Modificar `templates/train_model.html`:
     - Tres botones: "Entrenar Facial", "Entrenar Voz", "Entrenar Ambos"
     - Mostrar estadísticas separadas por modalidad
   - Modificar `static/js/train_model.js`:
     - Enviar parámetro `modality` en POST

3. **Actualizar Modelo de BD**
   - Tabla `ModelTraining`: Agregar campo `modality`
   - Solo un modelo activo por modalidad

**Entregables:**
- `src/recognition/trainer.py` con métodos separados
- Vista de entrenamiento multimodal
- Dos modelos entrenados: `face_classifier.h5` y `voice_classifier.h5`
- Metadata guardada en BD

---

### Fase 7: Implementación de Autenticación Multimodal (2-3 días)

**Objetivo:** Inferencia que usa ambos modelos y fusiona resultados para decisión final.

**Tareas:**

1. **Crear Reconocedor Multimodal**
   - Modificar `src/recognition/recognizer.py`:
     - Clase `MultimodalRecognizer` reemplaza `FaceRecognizer`
     - Cargar ambos modelos en memoria al iniciar:
       - `self.face_model = tf.keras.models.load_model()`
       - `self.voice_model = tf.keras.models.load_model()`
     - Método `recognize_face(face_embedding)`:
       - Input: 512 floats
       - Predicción → (name, confidence)
     - Método `recognize_voice(voice_embedding)`:
       - Input: 256 floats
       - Predicción → (name, confidence)
     - Método `fuse_predictions(face_name, face_conf, voice_name, voice_conf)`:
       - Si nombres coinciden:
         - `confidence_final = 0.6 × face_conf + 0.4 × voice_conf`
         - Autenticar si > 0.85
       - Si nombres NO coinciden:
         - Rechazar (posible ataque)
       - Retornar: `(final_name, final_confidence, authenticated)`

2. **Actualizar API de Login**
   - Modificar `src/api/views.py` → `api_recognize_login()`:
     - Cambiar de recibir imagen a recibir video
     - Flujo:
       1. Guardar video temporalmente
       2. `pipeline.process_login_video()` → embeddings
       3. `recognizer.recognize_face()` → predicción facial
       4. `recognizer.recognize_voice()` → predicción de voz
       5. `recognizer.fuse_predictions()` → decisión final
       6. Si autenticado:
          - Buscar `Person` en BD
          - Crear sesión Django
          - Guardar `RecognitionLog`
       7. Eliminar video temporal
       8. Retornar JSON con resultado

3. **Actualizar API de Registro**
   - Modificar `src/api/views.py` → `api_register_complete()`:
     - Cambiar de recibir encodings array a recibir video
     - Llamar `pipeline.process_registration_video()`
     - Pipeline guarda automáticamente en BD
     - Retornar: `{success: true, face_encodings_count, voice_encoding: true}`

4. **Actualizar Templates HTML**
   - `templates/login.html`:
     - Instrucciones claras para grabación
     - Feedback visual: "Analizando rostro... Analizando voz..."
     - Mostrar confianzas separadas si falla
   - `templates/register.html`:
     - Wizard de 2 pasos:
       1. Datos personales
       2. Grabación de video
     - Mostrar progreso: "Extrayendo embeddings faciales... Procesando audio..."
   - `templates/dashboard.html`:
     - Estadísticas multimodales:
       - Total personas, embeddings faciales, embeddings de voz
       - Estado de modelos (facial: ✅, voz: ✅)

**Entregables:**
- `src/recognition/recognizer.py` con fusión multimodal
- API de login multimodal funcional
- API de registro multimodal funcional
- Templates actualizados con nueva experiencia de usuario

---

### Fase 8: Testing y Validación (2-3 días)

**Objetivo:** Verificar funcionamiento correcto de todo el sistema.

**Tareas:**

1. **Pruebas Unitarias**
   - Crear `tests/test_video_processor.py`:
     - Separación de video
     - Manejo de videos corruptos
   - Crear `tests/test_audio_processor.py`:
     - Reducción de ruido
     - VAD
     - Casos extremos (audio muy ruidoso, muy corto)
   - Crear `tests/test_face_embedding.py`:
     - FaceNet con imágenes de calidad variable
   - Crear `tests/test_voice_embedding.py`:
     - Resemblyzer con diferentes hablantes
   - Crear `tests/test_fusion.py`:
     - Lógica de fusión con diferentes combinaciones

2. **Pruebas de Integración**
   - Registro completo de persona nueva
   - Entrenamiento de ambos modelos
   - Login exitoso
   - Rechazo de persona no registrada
   - Rechazo de ataque (rostro A + voz B)

3. **Pruebas de Seguridad**
   - Ataque con foto estática (debe rechazar por falta de audio)
   - Ataque con audio pregrabado
   - Validar umbrales de confianza

4. **Documentar Resultados**
   - Crear `tests/test_results.md` con todos los resultados
   - Guardar videos de prueba en `tests/test_videos/`

**Entregables:**
- Suite de tests con cobertura > 80%
- Documento de resultados de testing
- Videos de prueba

---

### Fase 9: Documentación y Limpieza (1-2 días)

**Objetivo:** Documentar sistema completo y preparar presentación.

**Tareas:**

1. **Actualizar Documentación**
   - Actualizar `README.md`:
     - Cambiar descripción a "Autenticación multimodal"
     - Nuevas instrucciones de instalación
     - Diagrama de arquitectura actualizado
   - Actualizar `INSTALL.md`:
     - Configuración de PostgreSQL
     - Instalación de ffmpeg
     - Troubleshooting
   - Crear `docs/multimodal_pipeline.md`:
     - Pipeline completo explicado
     - Diagramas de flujo
   - Crear `docs/model_architecture.md`:
     - Explicación de Transfer Learning
     - Justificación académica
   - Actualizar `info.md`:
     - Agregar secciones de video y audio

2. **Limpiar Código Legacy**
   - Mover archivos obsoletos a carpeta `legacy/`:
     - Scripts de MongoDB
     - Código comentado
   - Agregar docstrings a todas las funciones
   - Refactorizar nombres para claridad

3. **Preparar Presentación**
   - Crear `docs/justificacion_academica.md`:
     - Cómo se cumplen los requisitos del profesor
     - Explicación de Transfer Learning
   - Crear presentación PowerPoint/PDF (10 diapositivas)
   - Preparar demo en vivo con backup en video

**Entregables:**
- Documentación completa actualizada
- Código limpio y comentado
- Presentación lista para exponer
- Demo funcional

---

## 📊 Cronograma y Estimaciones

| Fase | Duración | Complejidad | Riesgo | Prioridad |
|------|----------|-------------|--------|-----------|
| 1. Análisis y Preparación | 1-2 días | Baja | Bajo | Alta |
| 2. Configuración del Entorno | 0.5-1 día | Media | Medio | Alta |
| 3. Migración de Datos | 2-3 días | Alta | Alto | Crítica |
| 4. Captura de Video | 2-3 días | Media | Medio | Alta |
| 5. Procesamiento Multimodal | 3-4 días | Alta | Alto | Crítica |
| 6. Entrenamiento | 2-3 días | Media | Medio | Alta |
| 7. Autenticación Multimodal | 2-3 días | Alta | Alto | Crítica |
| 8. Testing | 2-3 días | Media | Bajo | Alta |
| 9. Documentación | 1-2 días | Baja | Bajo | Media |
| **TOTAL** | **16-24 días** | **N/A** | **N/A** | **N/A** |

**Distribución de Esfuerzo:**
- **Preprocesamiento y Pipeline:** 40% (Fases 4-5)
- **ML y Entrenamiento:** 25% (Fases 6-7)
- **Migración de Datos:** 20% (Fase 3)
- **Testing y Documentación:** 15% (Fases 8-9)

**Ruta Crítica:**
Fase 3 → Fase 5 → Fase 7 (No se puede avanzar sin completar estas)

---

## ⚠️ Riesgos y Mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| Incompatibilidad PyTorch-TensorFlow | Media | Alto | Usar versiones específicas compatibles (PyTorch 2.1 + TF 2.20) |
| Modelos pre-entrenados muy pesados | Baja | Medio | Descargar una vez, cachear en `~/.cache/` |
| Audio con mucho ruido en producción | Alta | Alto | Validar SNR, rechazar audio de mala calidad |
| Performance lento al procesar video | Media | Medio | Usar GPU si disponible, optimizar con threading |
| Profesor cuestiona Transfer Learning | Baja | Alto | Preparar argumentación sólida con ejemplos de papers académicos |
| PostgreSQL difícil de configurar | Media | Medio | Usar SQLite como alternativa más simple |
| MediaRecorder no soportado en navegador | Baja | Alto | Validar compatibilidad, fallback con captura manual |

---

## 🎯 Criterios de Éxito

El proyecto se considera exitoso si cumple:

1. ✅ **Funcionalidad:** Sistema permite registro con video, entrenamiento y login multimodal
2. ✅ **Precisión:** Accuracy > 90% en autenticación (fusión rostro + voz)
3. ✅ **Seguridad:** Rechaza ataques básicos (foto estática, audio grabado)
4. ✅ **Requisito académico:** Transfer Learning correctamente justificado
5. ✅ **Documentación:** Código y arquitectura completamente documentados
6. ✅ **Demo:** Presentación funcional sin errores
7. ✅ **Código limpio:** Sin referencias a MongoDB, organizado y comentado
8. ✅ **Performance:** Registro < 30s, Login < 10s, Entrenamiento < 60s

---

## 🚀 Próximos Pasos Inmediatos

### Semana 1 (Días 1-5):
- ✅ Crear branch `feature/multimodal-auth`
- ✅ Backup completo de MongoDB
- ✅ Instalar dependencias nuevas
- ✅ Configurar PostgreSQL/SQLite
- ✅ Definir modelos Django
- ✅ Aplicar migraciones

### Semana 2 (Días 6-10):
- ✅ Implementar captura de video en frontend
- ✅ Crear procesador de video
- ✅ Integrar MTCNN + FaceNet
- ✅ Crear procesador de audio
- ✅ Integrar Resemblyzer

### Semana 3 (Días 11-15):
- ✅ Entrenar clasificadores faciales y de voz
- ✅ Implementar fusión multimodal
- ✅ Actualizar API de login
- ✅ Actualizar API de registro

### Semana 4 (Días 16-20):
- ✅ Testing exhaustivo
- ✅ Documentación final
- ✅ Preparar presentación
- ✅ Demo final

---

## 📚 Recursos de Referencia

### Papers y Documentación Técnica:
- **FaceNet:** Schroff et al. (2015) "FaceNet: A Unified Embedding for Face Recognition"
- **Transfer Learning:** Pan & Yang (2010) "A Survey on Transfer Learning"
- **Multimodal Fusion:** Atrey et al. (2010) "Multimodal Fusion for Multimedia Analysis"
- **Django ORM:** https://docs.djangoproject.com/en/5.2/topics/db/
- **facenet-pytorch:** https://github.com/timesler/facenet-pytorch
- **Resemblyzer:** https://github.com/resemble-ai/Resemblyzer

### Tutoriales y Ejemplos:
- MediaRecorder API: https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder
- MoviePy: https://zulko.github.io/moviepy/
- MTCNN Face Detection: https://github.com/ipazc/mtcnn

---

## 💡 Notas Finales

Este plan representa una **transformación completa del sistema** de un enfoque básico de reconocimiento facial a un sistema multimodal robusto y moderno. La clave del éxito está en:

1. **Trabajo incremental:** No romper el sistema actual hasta que el nuevo esté funcionando
2. **Pruebas constantes:** Validar cada componente antes de integrar
3. **Documentación continua:** Documentar decisiones mientras se toman
4. **Comunicación clara:** Justificar bien el uso de Transfer Learning al profesor

**El 70% del trabajo no es código, es ingeniería de datos:** Preprocesamiento de video, limpieza de audio, validación de calidad, manejo de casos extremos. Esto es lo que realmente diferencia un proyecto académico de un sistema profesional.

---

**Elaborado por:** GitHub Copilot  
**Fecha:** 5 de diciembre de 2025  
**Versión:** 1.0  
**Estado:** Listo para implementación  
**Próxima revisión:** Después de Fase 3 (migración de datos)
