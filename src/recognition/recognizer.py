"""
Módulo de reconocimiento multimodal usando clasificadores entrenados.

Fase 7: Autenticación Multimodal
- Carga modelos entrenados (facial + voz)
- Predicción con cada modalidad
- Fusión de confianzas para decisión final
"""
import os
import numpy as np
import tensorflow as tf
from typing import Optional, Tuple, List, Dict, Any
from django.conf import settings


class MultimodalRecognizer:
    """
    Reconocedor multimodal (rostro + voz).
    
    Carga clasificadores entrenados en Fase 6 y realiza:
    1. Predicción facial (FaceNet embeddings → Persona)
    2. Predicción de voz (Resemblyzer embeddings → Persona)
    3. Fusión de confianzas para autenticación
    """
    
    def __init__(self):
        """Inicializa el reconocedor multimodal"""
        # Modelos
        self.face_model: Optional[tf.keras.Model] = None
        self.voice_model: Optional[tf.keras.Model] = None
        
        # Clases (nombres de personas)
        self.face_classes: Optional[np.ndarray] = None
        self.voice_classes: Optional[np.ndarray] = None
        
        # Cargar modelos activos
        self.load_models()
    
    def load_models(self) -> Tuple[bool, bool]:
        """
        Carga ambos modelos activos desde la base de datos.
        
        Returns:
            Tupla (face_loaded, voice_loaded)
        """
        face_loaded = self.load_face_model()
        voice_loaded = self.load_voice_model()
        
        if face_loaded and voice_loaded:
            print("✅ Reconocedor multimodal inicializado correctamente")
        elif face_loaded:
            print("⚠️ Solo modelo facial cargado (voz no disponible)")
        elif voice_loaded:
            print("⚠️ Solo modelo de voz cargado (facial no disponible)")
        else:
            print("❌ No hay modelos entrenados disponibles")
        
        return face_loaded, voice_loaded
    
    def load_face_model(self) -> bool:
        """
        Carga el modelo facial activo desde Django ORM.
        
        Returns:
            True si se cargó exitosamente
        """
        try:
            from src.accounts.models import ModelTraining
            
            # Obtener modelo facial activo más reciente
            training = ModelTraining.objects.filter(
                modality='face',
                is_active=True
            ).order_by('-training_date').first()
            
            if not training:
                print("⚠️ No hay modelo facial entrenado")
                return False
            
            model_path = os.path.join(settings.MEDIA_ROOT, 'models', training.model_file)
            classes_path = os.path.join(settings.MEDIA_ROOT, 'models', training.classes_file)
            
            # Verificar archivos
            if not os.path.exists(model_path):
                print(f"❌ Modelo facial no encontrado: {model_path}")
                return False
            
            if not os.path.exists(classes_path):
                print(f"❌ Clases faciales no encontradas: {classes_path}")
                return False
            
            # Cargar
            self.face_model = tf.keras.models.load_model(model_path)
            self.face_classes = np.load(classes_path, allow_pickle=True)
            
            print(f"✅ Modelo facial cargado: {training.model_file}")
            print(f"   Clases: {list(self.face_classes)}")
            print(f"   Accuracy: {training.accuracy:.2%}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error cargando modelo facial: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def load_voice_model(self) -> bool:
        """
        Carga el modelo de voz activo desde Django ORM.
        
        Returns:
            True si se cargó exitosamente
        """
        try:
            from src.accounts.models import ModelTraining
            
            # Obtener modelo de voz activo más reciente
            training = ModelTraining.objects.filter(
                modality='voice',
                is_active=True
            ).order_by('-training_date').first()
            
            if not training:
                print("⚠️ No hay modelo de voz entrenado")
                return False
            
            model_path = os.path.join(settings.MEDIA_ROOT, 'models', training.model_file)
            classes_path = os.path.join(settings.MEDIA_ROOT, 'models', training.classes_file)
            
            # Verificar archivos
            if not os.path.exists(model_path):
                print(f"❌ Modelo de voz no encontrado: {model_path}")
                return False
            
            if not os.path.exists(classes_path):
                print(f"❌ Clases de voz no encontradas: {classes_path}")
                return False
            
            # Cargar
            self.voice_model = tf.keras.models.load_model(model_path)
            self.voice_classes = np.load(classes_path, allow_pickle=True)
            
            print(f"✅ Modelo de voz cargado: {training.model_file}")
            print(f"   Clases: {list(self.voice_classes)}")
            print(f"   Accuracy: {training.accuracy:.2%}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error cargando modelo de voz: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def predict_face(
        self,
        face_embedding: np.ndarray,
        confidence_threshold: float = 0.80
    ) -> Tuple[Optional[str], float]:
        """
        Predice persona desde embedding facial (FaceNet 512 dims).
        
        Args:
            face_embedding: Vector de 512 floats (FaceNet)
            confidence_threshold: Umbral mínimo de confianza
        
        Returns:
            Tupla (nombre, confianza)
        """
        if self.face_model is None or self.face_classes is None:
            print("⚠️ Modelo facial no disponible")
            return None, 0.0
        
        try:
            # Validar dimensión
            if len(face_embedding) != 512:
                print(f"⚠️ Dimensión incorrecta: {len(face_embedding)} (esperado 512)")
                return None, 0.0
            
            # Preparar entrada
            embedding_batch = face_embedding.reshape(1, -1)
            
            # Predicción
            prediction = self.face_model.predict(embedding_batch, verbose=0)[0]
            
            # Obtener clase con mayor probabilidad
            idx_max = np.argmax(prediction)
            confidence = float(prediction[idx_max])
            person_name = self.face_classes[idx_max]
            
            # Verificar umbral
            if confidence < confidence_threshold:
                return None, confidence
            
            return person_name, confidence
            
        except Exception as e:
            print(f"❌ Error en predicción facial: {e}")
            import traceback
            traceback.print_exc()
            return None, 0.0
    
    def predict_voice(
        self,
        voice_embedding: np.ndarray,
        confidence_threshold: float = 0.75
    ) -> Tuple[Optional[str], float]:
        """
        Predice persona desde embedding de voz (Resemblyzer 256 dims).
        
        Args:
            voice_embedding: Vector de 256 floats (Resemblyzer)
            confidence_threshold: Umbral mínimo de confianza
        
        Returns:
            Tupla (nombre, confianza)
        """
        if self.voice_model is None or self.voice_classes is None:
            print("⚠️ Modelo de voz no disponible")
            return None, 0.0
        
        try:
            # Validar dimensión
            if len(voice_embedding) != 256:
                print(f"⚠️ Dimensión incorrecta: {len(voice_embedding)} (esperado 256)")
                return None, 0.0
            
            # Preparar entrada
            embedding_batch = voice_embedding.reshape(1, -1)
            
            # Predicción
            prediction = self.voice_model.predict(embedding_batch, verbose=0)[0]
            
            # Obtener clase con mayor probabilidad
            idx_max = np.argmax(prediction)
            confidence = float(prediction[idx_max])
            person_name = self.voice_classes[idx_max]
            
            # Verificar umbral
            if confidence < confidence_threshold:
                return None, confidence
            
            return person_name, confidence
            
        except Exception as e:
            print(f"❌ Error en predicción de voz: {e}")
            import traceback
            traceback.print_exc()
            return None, 0.0
    
    def authenticate(
        self,
        face_embedding: np.ndarray,
        voice_embedding: np.ndarray,
        fusion_threshold: float = 0.85,
        face_weight: float = 0.6,
        voice_weight: float = 0.4
    ) -> Dict[str, Any]:
        """
        Autenticación multimodal con fusión de confianzas.
        
        Args:
            face_embedding: Vector de 512 floats (FaceNet)
            voice_embedding: Vector de 256 floats (Resemblyzer)
            fusion_threshold: Umbral de confianza fusionada (default: 0.85)
            face_weight: Peso de la modalidad facial (default: 0.6)
            voice_weight: Peso de la modalidad de voz (default: 0.4)
        
        Returns:
            Diccionario con resultado de autenticación:
            {
                'authenticated': bool,
                'person': str | None,
                'confidence': float,
                'face_confidence': float,
                'voice_confidence': float,
                'face_prediction': str | None,
                'voice_prediction': str | None,
                'reason': str (si falla)
            }
        """
        print("\n" + "="*60)
        print("🔐 AUTENTICACIÓN MULTIMODAL")
        print("="*60)
        
        # Predicciones individuales (sin umbral, solo confianza)
        face_name, face_conf = self.predict_face(face_embedding, confidence_threshold=0.0)
        voice_name, voice_conf = self.predict_voice(voice_embedding, confidence_threshold=0.0)
        
        # Convertir numpy.float32 a float de Python para JSON serialization
        face_conf = float(face_conf)
        voice_conf = float(voice_conf)
        
        print(f"👁️  Predicción facial: {face_name} ({face_conf:.2%})")
        print(f"🎤 Predicción voz: {voice_name} ({voice_conf:.2%})")
        
        # Verificar que ambos modelos están disponibles
        if face_name is None and voice_name is None:
            return {
                'authenticated': False,
                'person': None,
                'confidence': 0.0,
                'face_confidence': face_conf,
                'voice_confidence': voice_conf,
                'face_prediction': None,
                'voice_prediction': None,
                'reason': 'No hay modelos disponibles'
            }
        
        # Si solo hay un modelo, usar ese
        if face_name is None:
            print("⚠️  Solo voz disponible")
            authenticated = voice_conf >= fusion_threshold
            return {
                'authenticated': authenticated,
                'person': voice_name if authenticated else None,
                'confidence': voice_conf,
                'face_confidence': 0.0,
                'voice_confidence': voice_conf,
                'face_prediction': None,
                'voice_prediction': voice_name,
                'reason': 'Bajo umbral' if not authenticated else None
            }
        
        if voice_name is None:
            print("⚠️  Solo rostro disponible")
            authenticated = face_conf >= fusion_threshold
            return {
                'authenticated': authenticated,
                'person': face_name if authenticated else None,
                'confidence': face_conf,
                'face_confidence': face_conf,
                'voice_confidence': 0.0,
                'face_prediction': face_name,
                'voice_prediction': None,
                'reason': 'Bajo umbral' if not authenticated else None
            }
        
        # Fusión multimodal: Validar coincidencia de nombres
        if face_name != voice_name:
            print(f"❌ MISMATCH: Rostro dice '{face_name}', voz dice '{voice_name}'")
            return {
                'authenticated': False,
                'person': None,
                'confidence': 0.0,
                'face_confidence': face_conf,
                'voice_confidence': voice_conf,
                'face_prediction': face_name,
                'voice_prediction': voice_name,
                'reason': f'Mismatch: rostro y voz no coinciden ({face_name} vs {voice_name})'
            }
        
        # Fusión ponderada
        confidence_fusion = float(face_weight * face_conf + voice_weight * voice_conf)
        print(f"🔄 Fusión: {face_weight}×{face_conf:.2%} + {voice_weight}×{voice_conf:.2%} = {confidence_fusion:.2%}")
        
        # Decisión final
        if confidence_fusion >= fusion_threshold:
            print(f"✅ AUTENTICADO: {face_name} (confianza: {confidence_fusion:.2%})")
            print("="*60 + "\n")
            return {
                'authenticated': True,
                'person': face_name,
                'confidence': confidence_fusion,
                'face_confidence': face_conf,
                'voice_confidence': voice_conf,
                'face_prediction': face_name,
                'voice_prediction': voice_name,
                'reason': None
            }
        else:
            print(f"❌ RECHAZADO: Confianza baja {confidence_fusion:.2%} < {fusion_threshold:.2%}")
            print("="*60 + "\n")
            return {
                'authenticated': False,
                'person': face_name,
                'confidence': confidence_fusion,
                'face_confidence': face_conf,
                'voice_confidence': voice_conf,
                'face_prediction': face_name,
                'voice_prediction': voice_name,
                'reason': f'Confianza insuficiente: {confidence_fusion:.2%} < {fusion_threshold:.2%}'
            }
    
    def batch_predict_face(
        self,
        face_embeddings: np.ndarray,
        confidence_threshold: float = 0.80
    ) -> List[Tuple[Optional[str], float]]:
        """
        Predice múltiples rostros en batch.
        
        Args:
            face_embeddings: Array de shape (N, 512)
            confidence_threshold: Umbral mínimo
        
        Returns:
            Lista de tuplas (nombre, confianza)
        """
        if self.face_model is None or self.face_classes is None:
            return [(None, 0.0)] * len(face_embeddings)
        
        try:
            predictions = self.face_model.predict(face_embeddings, verbose=0)
            
            results = []
            for pred in predictions:
                idx_max = np.argmax(pred)
                confidence = float(pred[idx_max])
                name = self.face_classes[idx_max] if confidence >= confidence_threshold else None
                results.append((name, confidence))
            
            return results
            
        except Exception as e:
            print(f"❌ Error en batch facial: {e}")
            return [(None, 0.0)] * len(face_embeddings)
    
    def get_top_predictions(
        self,
        face_embedding: np.ndarray,
        voice_embedding: Optional[np.ndarray] = None,
        top_k: int = 3
    ) -> Dict[str, List[Tuple[str, float]]]:
        """
        Obtiene top-K predicciones para ambas modalidades.
        
        Args:
            face_embedding: Vector de 512 floats
            voice_embedding: Vector de 256 floats (opcional)
            top_k: Número de predicciones
        
        Returns:
            Diccionario con listas de (nombre, confianza)
        """
        result = {'face': [], 'voice': []}
        
        # Top-K facial
        if self.face_model is not None and self.face_classes is not None:
            try:
                pred = self.face_model.predict(face_embedding.reshape(1, -1), verbose=0)[0]
                top_indices = np.argsort(pred)[-top_k:][::-1]
                result['face'] = [
                    (self.face_classes[idx], float(pred[idx]))
                    for idx in top_indices
                ]
            except Exception as e:
                print(f"⚠️ Error en top-K facial: {e}")
        
        # Top-K voz
        if voice_embedding is not None and self.voice_model is not None and self.voice_classes is not None:
            try:
                pred = self.voice_model.predict(voice_embedding.reshape(1, -1), verbose=0)[0]
                top_indices = np.argsort(pred)[-top_k:][::-1]
                result['voice'] = [
                    (self.voice_classes[idx], float(pred[idx]))
                    for idx in top_indices
                ]
            except Exception as e:
                print(f"⚠️ Error en top-K voz: {e}")
        
        return result
    
    def is_ready(self) -> bool:
        """Verifica si el reconocedor está listo (al menos un modelo cargado)"""
        return (self.face_model is not None and self.face_classes is not None) or \
               (self.voice_model is not None and self.voice_classes is not None)
    
    def is_multimodal_ready(self) -> bool:
        """Verifica si ambos modelos están cargados"""
        return (self.face_model is not None and self.face_classes is not None) and \
               (self.voice_model is not None and self.voice_classes is not None)
    
    def get_available_modalities(self) -> List[str]:
        """Retorna lista de modalidades disponibles"""
        modalities = []
        if self.face_model is not None:
            modalities.append('face')
        if self.voice_model is not None:
            modalities.append('voice')
        return modalities
    
    def get_classes_info(self) -> Dict[str, Any]:
        """Retorna información sobre las clases de ambas modalidades"""
        return {
            'face': {
                'available': self.face_classes is not None,
                'num_classes': len(self.face_classes) if self.face_classes is not None else 0,
                'classes': list(self.face_classes) if self.face_classes is not None else []
            },
            'voice': {
                'available': self.voice_classes is not None,
                'num_classes': len(self.voice_classes) if self.voice_classes is not None else 0,
                'classes': list(self.voice_classes) if self.voice_classes is not None else []
            }
        }
