"""
Vistas HTML del módulo de cuentas (accounts).
Maneja login, registro, dashboard y logout.
"""
from django.shortcuts import render, redirect
from django.contrib import messages
from datetime import datetime
from src.accounts.serializers import PersonSerializer


def login_view(request):
    """
    Vista de login con reconocimiento facial.
    
    GET: Muestra página de login
    """
    return render(request, 'login.html')


def register_page(request):
    """
    Vista de registro con captura facial.
    
    GET: Muestra página de registro con 3 pasos:
         1. Datos personales
         2. Captura facial (400-600 encodings + 6 muestras)
         3. Confirmación
    """
    return render(request, 'register.html')


def dashboard(request):
    """
    Dashboard principal del sistema.
    
    Muestra:
    - Estadísticas generales
    - Lista de personas registradas
    - Estado del modelo
    
    Requiere autenticación mediante reconocimiento facial
    (excepto cuando no hay modelo entrenado - modo admin)
    """
    # Obtener info del usuario desde sesión
    user_name = request.session.get('user_name', 'Administrador')
    user_department = request.session.get('user_department', 'Sistema')
    
    # VERIFICACIÓN DESHABILITADA TEMPORALMENTE PARA PRIMER ENTRENAMIENTO
    # Permitir acceso directo si no hay modelo entrenado
    try:
        from src.accounts.models import ModelTraining
        model_exists = ModelTraining.objects.filter(is_active=True).exists()
        
        # Si no hay modelo entrenado, permitir acceso directo
        if not model_exists:
            messages.info(request, '⚠️ Modo administrador: No hay modelo entrenado. Por favor entrena el modelo primero.')
            request.session['authenticated'] = True
            request.session['user_name'] = 'Administrador'
            request.session['user_department'] = 'Sistema'
    except Exception as e:
        print(f"⚠️ Error verificando modelo: {e}")
    
    # Verificar si hay usuario reconocido (solo si ya hay modelo)
    if not request.session.get('authenticated'):
        messages.warning(request, 'Debes autenticarte con reconocimiento facial')
        return redirect('login')
    
    context = {
        'user_name': user_name,
        'user_department': user_department
    }
    return render(request, 'dashboard.html', context)


def train_model_view(request):
    """
    Vista para entrenar modelos multimodales (rostro + voz).
    
    GET: Muestra página con lista de personas y estadísticas por modalidad
    POST: Inicia entrenamiento según modalidad especificada
          - modality='face': Solo clasificador facial
          - modality='voice': Solo clasificador de voz
          - modality='both': Ambos clasificadores
    
    NOTA: Esta vista es accesible sin autenticación cuando no hay modelos entrenados
          para permitir el entrenamiento inicial.
    """
    # ✅ PERMITIR ACCESO SIN AUTENTICACIÓN si no hay modelos entrenados
    from src.accounts.models import ModelTraining
    has_models = ModelTraining.objects.filter(is_active=True).exists()
    
    if not has_models:
        # Modo bootstrap: permitir acceso sin autenticación para entrenamiento inicial
        request.session['authenticated'] = True
        request.session['user_name'] = 'Administrador (Modo Bootstrap)'
        request.session['user_department'] = 'Sistema'
        messages.info(request, '🔓 Modo Bootstrap: Acceso temporal para entrenamiento inicial')
    
    if request.method == 'POST':
        try:
            from src.recognition.trainer import ModelTrainer
            from src.accounts.models import ModelTraining, Person
            
            # Obtener modalidad del request
            modality = request.POST.get('modality', 'both')
            
            trainer = ModelTrainer()
            
            # Entrenar según modalidad
            if modality == 'face':
                result = trainer.train_face_classifier()
                results_list = [result] if result.get('success') else []
            elif modality == 'voice':
                result = trainer.train_voice_classifier()
                results_list = [result] if result.get('success') else []
            elif modality == 'both':
                combined_result = trainer.train_both()
                results_list = []
                if combined_result['face_result'] and combined_result['face_result'].get('success'):
                    results_list.append(combined_result['face_result'])
                if combined_result['voice_result'] and combined_result['voice_result'].get('success'):
                    results_list.append(combined_result['voice_result'])
            else:
                messages.error(request, f"❌ Modalidad inválida: {modality}")
                return redirect('train_model')
            
            # Guardar resultados en BD (Django ORM)
            success_count = 0
            for result in results_list:
                if result.get('success'):
                    try:
                        # Crear registro de entrenamiento
                        ModelTraining.objects.create(
                            modality=result['modality'],
                            model_file=result['model_filename'],
                            classes_file=result['classes_filename'],
                            accuracy=result['accuracy'],
                            val_accuracy=result.get('val_accuracy'),
                            num_classes=result['num_classes'],
                            total_samples=result['total_samples'],
                            training_time=result['training_time'],
                            is_active=True,
                            metadata={
                                'classes': result['classes']
                            }
                        )
                        success_count += 1
                        
                        modality_name = 'Facial' if result['modality'] == 'face' else 'Voz'
                        messages.success(
                            request,
                            f"✅ ¡Modelo {modality_name} entrenado! Precisión: {result['accuracy']:.1%} | "
                            f"Val: {result.get('val_accuracy', 0):.1%} | "
                            f"Muestras: {result['total_samples']} | Clases: {result['num_classes']}"
                        )
                    except Exception as e:
                        messages.error(request, f"❌ Error guardando modelo {result['modality']}: {str(e)}")
                else:
                    error_msg = result.get('error', 'Error desconocido')
                    modality_name = 'Facial' if result.get('modality') == 'face' else 'Voz'
                    messages.error(request, f"❌ Error en modelo {modality_name}: {error_msg}")
            
            if success_count == 0:
                messages.error(request, "❌ No se pudo entrenar ningún modelo")
            
        except Exception as e:
            messages.error(request, f"❌ Error durante el entrenamiento: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return redirect('train_model')
    
    # GET: Mostrar página
    from src.accounts.models import Person, FaceEncoding, VoiceEncoding, ModelTraining
    
    # Estadísticas por persona
    persons = Person.objects.filter(is_active=True).order_by('name')
    persons_data = []
    for person in persons:
        persons_data.append({
            'name': person.name,
            'email': person.email,
            'face_encodings': person.get_face_encodings_count(),
            'voice_encodings': person.get_voice_encodings_count(),
        })
    
    # Estadísticas generales
    total_face_encodings = FaceEncoding.objects.count()
    total_voice_encodings = VoiceEncoding.objects.count()
    
    # Últimos entrenamientos por modalidad
    latest_face_training = ModelTraining.objects.filter(
        modality='face',
        is_active=True
    ).order_by('-training_date').first()
    
    latest_voice_training = ModelTraining.objects.filter(
        modality='voice',
        is_active=True
    ).order_by('-training_date').first()
    
    context = {
        'persons': persons_data,
        'total_persons': persons.count(),
        'total_face_encodings': total_face_encodings,
        'total_voice_encodings': total_voice_encodings,
        'latest_face_training': latest_face_training,
        'latest_voice_training': latest_voice_training,
    }
    
    return render(request, 'train_model.html', context)


def recognition_view(request):
    """
    Vista de reconocimiento en tiempo real.
    
    Muestra interfaz con:
    - Video en tiempo real
    - Detección y reconocimiento de rostros
    - Estadísticas de reconocimientos
    - Log de eventos
    """
    from src.recognition.pipeline import FaceRecognitionPipeline
    
    pipeline = FaceRecognitionPipeline()
    
    context = {
        'model_loaded': pipeline.is_model_loaded(),
        'available_classes': pipeline.get_classes_list()
    }
    return render(request, 'recognition.html', context)


def logout_view(request):
    """
    Cerrar sesión del usuario.
    
    Limpia toda la información de sesión y redirige al login.
    """
    request.session.flush()
    messages.success(request, 'Sesión cerrada exitosamente')
    return redirect('login')
