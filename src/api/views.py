"""
APIs JSON del sistema de reconocimiento multimodal.
Solo incluye endpoints activos que usan PostgreSQL y videos completos.

LEGACY (eliminado): Las funciones que usaban MongoDB y procesaban frames individuales
fueron eliminadas. Ver views.py.BACKUP_MONGO para historial.
"""
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from datetime import datetime
import json
import os
import numpy as np
from django.conf import settings

from src.accounts.serializers import (
    PersonSerializer,
    EncodingSerializer,
    RecognitionLogSerializer
)


# ============================================================================
# APIs MULTIMODALES CON POSTGRESQL
# ============================================================================

@csrf_exempt
@require_http_methods(["POST"])
def api_upload_video_registration(request):
    """
    API para recibir video de registro multimodal (video + audio).
    
    POST Data (multipart/form-data):
        name: str - Nombre completo
        email: str - Correo electrónico
        department: str - Departamento
        video: File - Archivo de video (.webm, .mp4, .mkv)
    
    Validaciones:
        - Extensión válida (.webm, .mp4, .mkv)
        - Tamaño < 50MB
        - Duración entre 3-15 segundos (validación básica por tamaño)
    
    Response:
        - success: bool
        - message: str
        - video_id: str (nombre del archivo guardado)
        - video_path: str (ruta relativa)
    """
    try:
        # Validar datos del formulario
        name = request.POST.get('name')
        email = request.POST.get('email', '')
        department = request.POST.get('department', '')
        video_file = request.FILES.get('video')
        
        if not name:
            return JsonResponse({'success': False, 'error': 'Nombre es requerido'}, status=400)
        
        if not video_file:
            return JsonResponse({'success': False, 'error': 'Video es requerido'}, status=400)
        
        # Validar extensión
        allowed_extensions = ['.webm', '.mp4', '.mkv']
        file_ext = os.path.splitext(video_file.name)[1].lower()
        
        if file_ext not in allowed_extensions:
            return JsonResponse({
                'success': False,
                'error': f'Extensión no válida. Permitidas: {", ".join(allowed_extensions)}'
            }, status=400)
        
        # Validar tamaño (50MB = 52428800 bytes)
        max_size = 50 * 1024 * 1024  # 50MB
        if video_file.size > max_size:
            return JsonResponse({
                'success': False,
                'error': f'Video muy grande ({video_file.size / 1024 / 1024:.2f}MB). Máximo: 50MB'
            }, status=400)
        
        # Validación aproximada de duración por tamaño
        # Aproximadamente 1-2MB por segundo de video WebM con audio
        min_size = 2 * 1024 * 1024  # ~10 segundos mínimo
        if video_file.size < min_size:
            return JsonResponse({
                'success': False,
                'error': f'Video muy corto. Graba al menos 10-15 segundos.'
            }, status=400)
        
        # Crear directorio para videos de esta persona
        person_name_safe = name.replace(' ', '_').replace('/', '_')
        video_dir = os.path.join(settings.MEDIA_ROOT, 'videos', person_name_safe)
        os.makedirs(video_dir, exist_ok=True)
        
        # Generar nombre único para el video
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        video_filename = f'{person_name_safe}_{timestamp}{file_ext}'
        video_path = os.path.join(video_dir, video_filename)
        
        # Guardar video
        with open(video_path, 'wb+') as destination:
            for chunk in video_file.chunks():
                destination.write(chunk)
        
        # Ruta relativa desde MEDIA_ROOT
        relative_path = os.path.join('videos', person_name_safe, video_filename)
        
        print(f"✓ Video guardado: {relative_path} ({video_file.size / 1024 / 1024:.2f}MB)")
        
        # ✅ FASE 5: Procesar video con pipeline multimodal
        try:
            from src.recognition.pipeline import MultimodalPipeline
            
            pipeline = MultimodalPipeline()
            result = pipeline.process_registration_video(
                video_path=video_path,
                person_name=name,
                person_email=email,
                person_department=department
            )
            
            if result['success']:
                # ✅ AUTO-ENTRENAMIENTO: Si hay 2+ personas, entrenar automáticamente
                from src.accounts.models import Person, ModelTraining
                from src.recognition.trainer import ModelTrainer
                
                total_persons = Person.objects.filter(is_active=True).count()
                training_triggered = False
                training_message = ""
                
                if total_persons >= 2:
                    # Verificar si ya hay modelos entrenados
                    has_face_model = ModelTraining.objects.filter(modality='face', is_active=True).exists()
                    has_voice_model = ModelTraining.objects.filter(modality='voice', is_active=True).exists()
                    
                    if not (has_face_model and has_voice_model):
                        print(f"🚀 AUTO-ENTRENAMIENTO: Detectadas {total_persons} personas. Entrenando modelos...")
                        try:
                            trainer = ModelTrainer()
                            combined_result = trainer.train_both()
                            
                            # Guardar modelos entrenados
                            if combined_result['face_result'] and combined_result['face_result'].get('success'):
                                ModelTraining.objects.create(
                                    modality='face',
                                    model_file=combined_result['face_result']['model_filename'],
                                    classes_file=combined_result['face_result']['classes_filename'],
                                    accuracy=combined_result['face_result']['accuracy'],
                                    val_accuracy=combined_result['face_result'].get('val_accuracy'),
                                    num_classes=combined_result['face_result']['num_classes'],
                                    total_samples=combined_result['face_result']['total_samples'],
                                    training_time=combined_result['face_result']['training_time'],
                                    is_active=True,
                                    metadata={'classes': combined_result['face_result']['classes']}
                                )
                            
                            if combined_result['voice_result'] and combined_result['voice_result'].get('success'):
                                ModelTraining.objects.create(
                                    modality='voice',
                                    model_file=combined_result['voice_result']['model_filename'],
                                    classes_file=combined_result['voice_result']['classes_filename'],
                                    accuracy=combined_result['voice_result']['accuracy'],
                                    val_accuracy=combined_result['voice_result'].get('val_accuracy'),
                                    num_classes=combined_result['voice_result']['num_classes'],
                                    total_samples=combined_result['voice_result']['total_samples'],
                                    training_time=combined_result['voice_result']['training_time'],
                                    is_active=True,
                                    metadata={'classes': combined_result['voice_result']['classes']}
                                )
                            
                            training_triggered = True
                            training_message = "✅ Modelos entrenados automáticamente. Ya puedes iniciar sesión."
                            print(f"✅ Entrenamiento automático completado")
                        except Exception as train_error:
                            print(f"⚠ Error en entrenamiento automático: {train_error}")
                            training_message = "⚠ Error en entrenamiento automático. Entrena manualmente en /train/"
                
                response_data = {
                    'success': True,
                    'message': result['message'],
                    'video_id': video_filename,
                    'video_path': relative_path,
                    'person_id': result['person_id'],
                    'face_encodings': result['face_encodings_count'],
                    'voice_encodings': result['voice_encodings_count'],
                    'size_mb': round(video_file.size / 1024 / 1024, 2),
                    'total_persons': total_persons,
                    'training_triggered': training_triggered
                }
                
                if training_message:
                    response_data['training_message'] = training_message
                
                return JsonResponse(response_data)
            else:
                return JsonResponse({
                    'success': False,
                    'error': result['message']
                }, status=500)
                
        except Exception as pipeline_error:
            print(f"⚠ Error en pipeline multimodal: {pipeline_error}")
            import traceback
            print(traceback.format_exc())
            
            # Retornar éxito de guardado pero advertir de fallo en procesamiento
            return JsonResponse({
                'success': True,
                'message': f'Video guardado pero error en procesamiento: {str(pipeline_error)}',
                'video_id': video_filename,
                'video_path': relative_path,
                'size_mb': round(video_file.size / 1024 / 1024, 2),
                'warning': 'Video guardado, encodings no generados'
            })
        
    except Exception as e:
        import traceback
        print(f"❌ Error en api_upload_video_registration: {traceback.format_exc()}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def api_upload_video_login(request):
    """
    API para recibir video de login multimodal (video + audio de 5 segundos).
    
    POST Data (multipart/form-data):
        video: File - Archivo de video (.webm, .mp4, .mkv)
    
    Validaciones:
        - Extensión válida (.webm, .mp4, .mkv)
        - Tamaño < 20MB (videos cortos de 3-5 segundos)
    
    Response:
        - success: bool
        - authenticated: bool
        - name: str (si autenticado)
        - confidence: float
        - redirect_url: str (si autenticado)
        - message: str
    """
    try:
        video_file = request.FILES.get('video')
        
        if not video_file:
            return JsonResponse({'success': False, 'error': 'Video es requerido'}, status=400)
        
        # Validar extensión
        allowed_extensions = ['.webm', '.mp4', '.mkv']
        file_ext = os.path.splitext(video_file.name)[1].lower()
        
        if file_ext not in allowed_extensions:
            return JsonResponse({
                'success': False,
                'error': f'Extensión no válida. Permitidas: {", ".join(allowed_extensions)}'
            }, status=400)
        
        # Validar tamaño (20MB max para login)
        max_size = 20 * 1024 * 1024  # 20MB
        if video_file.size > max_size:
            return JsonResponse({
                'success': False,
                'error': f'Video muy grande ({video_file.size / 1024 / 1024:.2f}MB). Máximo: 20MB'
            }, status=400)
        
        # Guardar video temporalmente
        temp_dir = os.path.join(settings.MEDIA_ROOT, 'temp_login')
        os.makedirs(temp_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        temp_video_path = os.path.join(temp_dir, f'login_{timestamp}{file_ext}')
        
        with open(temp_video_path, 'wb+') as destination:
            for chunk in video_file.chunks():
                destination.write(chunk)
        
        print(f"✓ Video de login guardado temporalmente: {temp_video_path} ({video_file.size / 1024 / 1024:.2f}MB)")
        
        # ✅ FASE 5: Extraer features del video
        try:
            from src.recognition.pipeline import MultimodalPipeline
            
            pipeline = MultimodalPipeline()
            result = pipeline.process_login_video(video_path=temp_video_path)
            
            if not result['success']:
                return JsonResponse({
                    'success': True,
                    'authenticated': False,
                    'message': result['message']
                })
            
            # ✅ FASE 7: Autenticación multimodal con fusión de confianzas
            from src.recognition.recognizer import MultimodalRecognizer
            from src.accounts.models import Person, RecognitionLog
            
            recognizer = MultimodalRecognizer()
            
            # Verificar que hay modelos disponibles
            if not recognizer.is_ready():
                return JsonResponse({
                    'success': False,
                    'error': 'No hay modelos entrenados. Por favor entrena los modelos primero.',
                    'redirect_url': '/train/'
                }, status=400)
            
            # Obtener embeddings del resultado
            face_embeddings = result.get('face_embeddings', [])
            voice_embedding = result.get('voice_embedding')
            
            # Validar que tengamos al menos un embedding
            if len(face_embeddings) == 0 and voice_embedding is None:
                return JsonResponse({
                    'success': True,
                    'authenticated': False,
                    'message': 'No se detectaron rostros ni voz en el video. Intenta de nuevo con mejor iluminación y audio.'
                })
            
            # Usar promedio de rostros detectados (si hay múltiples frames)
            if len(face_embeddings) > 0:
                face_embedding_avg = np.mean(face_embeddings, axis=0)
                print(f"📊 Promediando {len(face_embeddings)} embeddings faciales")
            else:
                face_embedding_avg = None
            
            # Autenticar
            auth_result = recognizer.authenticate(
                face_embedding=face_embedding_avg if face_embedding_avg is not None else np.zeros(512),
                voice_embedding=voice_embedding if voice_embedding is not None else np.zeros(256),
                fusion_threshold=0.85,
                face_weight=0.6,
                voice_weight=0.4
            )
            
            # Guardar log en BD
            try:
                person = None
                if auth_result['authenticated'] and auth_result['person']:
                    person = Person.objects.filter(name=auth_result['person'], is_active=True).first()
                
                RecognitionLog.objects.create(
                    person=person,
                    confidence_face=auth_result.get('face_confidence'),
                    confidence_voice=auth_result.get('voice_confidence'),
                    confidence_fusion=auth_result.get('confidence'),
                    success=auth_result['authenticated'],
                    metadata={
                        'face_prediction': auth_result.get('face_prediction'),
                        'voice_prediction': auth_result.get('voice_prediction'),
                        'reason': auth_result.get('reason'),
                        'num_faces': len(face_embeddings),
                        'has_voice': voice_embedding is not None
                    }
                )
            except Exception as log_error:
                print(f"⚠️ Error guardando log: {log_error}")
            
            # Si autenticación exitosa, crear sesión
            if auth_result['authenticated']:
                if person:
                    request.session['authenticated'] = True
                    request.session['user_name'] = person.name
                    request.session['user_email'] = person.email
                    request.session['user_department'] = person.department
                    
                    print(f"✅ Sesión creada para {person.name}")
                    
                    return JsonResponse({
                        'success': True,
                        'authenticated': True,
                        'person': person.name,
                        'email': person.email,
                        'department': person.department,
                        'confidence': auth_result['confidence'],
                        'face_confidence': auth_result.get('face_confidence'),
                        'voice_confidence': auth_result.get('voice_confidence'),
                        'redirect_url': '/dashboard/',
                        'message': f'¡Bienvenido {person.name}!'
                    })
                else:
                    # Persona reconocida pero no existe en BD (caso raro)
                    return JsonResponse({
                        'success': True,
                        'authenticated': False,
                        'message': f'Usuario {auth_result["person"]} reconocido pero no encontrado en base de datos'
                    })
            else:
                # Autenticación fallida
                return JsonResponse({
                    'success': True,
                    'authenticated': False,
                    'reason': auth_result.get('reason', 'Autenticación fallida'),
                    'confidence': auth_result.get('confidence', 0.0),
                    'face_confidence': auth_result.get('face_confidence'),
                    'voice_confidence': auth_result.get('voice_confidence'),
                    'face_prediction': auth_result.get('face_prediction'),
                    'voice_prediction': auth_result.get('voice_prediction'),
                    'message': auth_result.get('reason', 'No se pudo autenticar. Intenta de nuevo.')
                })
            
        except Exception as e:
            print(f"❌ Error procesando video de login: {e}")
            import traceback
            print(traceback.format_exc())
            
            return JsonResponse({
                'success': False,
                'error': f'Error en autenticación: {str(e)}'
            }, status=500)
        finally:
            # Limpiar archivo temporal
            try:
                if os.path.exists(temp_video_path):
                    os.remove(temp_video_path)
                    print(f"🗑️ Archivo temporal eliminado: {temp_video_path}")
            except Exception as cleanup_error:
                print(f"⚠️ Error eliminando archivo temporal: {cleanup_error}")
        
    except Exception as e:
        import traceback
        print(f"❌ Error en api_upload_video_login: {traceback.format_exc()}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
