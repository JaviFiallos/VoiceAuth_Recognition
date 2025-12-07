# VoiceAuth_Recognition

Sistema de autenticación biométrica multimodal utilizando reconocimiento facial y de voz.

## Características

- **Autenticación Multimodal**: Combina reconocimiento facial (FaceNet) y de voz (Resemblyzer)
- **Backend**: Django 5.2.8 con PostgreSQL
- **Deep Learning**: PyTorch con facenet-pytorch y resemblyzer
- **Procesamiento de Video**: MoviePy para extracción de frames y audio
- **Detección Facial**: MTCNN (Multi-task Cascaded Convolutional Networks)

## Tecnologías

- Python 3.13
- Django 5.2.8
- PostgreSQL 15
- PyTorch 2.9.1
- facenet-pytorch 2.5.3
- resemblyzer 0.1.4
- MoviePy 2.2.1

## Instalación

Ver `INSTALL.md` para instrucciones detalladas de instalación.

## Uso

1. Iniciar servidor: `python manage.py runserver`
2. Registrar usuario: `/register/`
3. Entrenar modelos: `/train/`
4. Iniciar sesión: `/login/`

## Estructura del Proyecto

- `src/`: Código fuente principal
  - `accounts/`: Modelos Django y vistas
  - `api/`: Endpoints REST para video processing
  - `recognition/`: Pipeline de reconocimiento multimodal
- `static/`: CSS y JavaScript
- `templates/`: Templates HTML
- `media/`: Videos, audios y modelos entrenados

## Licencia

MIT License
