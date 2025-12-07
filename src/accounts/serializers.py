"""
Serializadores para transformar modelos Django a formato JSON y viceversa.
Sistema multimodal con PostgreSQL.
"""
from datetime import datetime
from typing import Dict, Any, List, Optional
from .models import Person, FaceEncoding, VoiceEncoding, VideoSample, ModelTraining, RecognitionLog


class PersonSerializer:
    """Serializa modelo Person de Django ORM"""
    
    @staticmethod
    def to_dict(person: Person) -> Dict[str, Any]:
        """Convierte instancia de Person a diccionario serializable"""
        return {
            'id': person.id,
            'name': person.name,
            'email': person.email,
            'department': person.department,
            'is_active': person.is_active,
            'created_at': person.created_at.isoformat(),
            'updated_at': person.updated_at.isoformat(),
            'total_face_encodings': person.get_face_encodings_count(),
            'total_voice_encodings': person.get_voice_encodings_count()
        }
    
    @staticmethod
    def to_dict_list(persons) -> List[Dict[str, Any]]:
        """Serializa queryset o lista de personas"""
        return [PersonSerializer.to_dict(p) for p in persons]
    
    @staticmethod
    def create_from_form(name: str, email: str, department: str = '') -> Person:
        """Crea y guarda nueva instancia de Person"""
        person = Person(name=name, email=email, department=department, is_active=True)
        person.save()
        return person


class EncodingSerializer:
    """Serializa modelos de encodings faciales y de voz"""
    
    @staticmethod
    def face_to_dict(encoding: FaceEncoding) -> Dict[str, Any]:
        """Convierte FaceEncoding a diccionario"""
        return {
            'id': encoding.id,
            'person_id': encoding.person.id,
            'person_name': encoding.person.name,
            'quality_score': encoding.quality_score,
            'frame_number': encoding.frame_number,
            'embedding_dimension': len(encoding.embedding) if isinstance(encoding.embedding, list) else 512,
            'created_at': encoding.created_at.isoformat()
        }
    
    @staticmethod
    def voice_to_dict(encoding: VoiceEncoding) -> Dict[str, Any]:
        """Convierte VoiceEncoding a diccionario"""
        return {
            'id': encoding.id,
            'person_id': encoding.person.id,
            'person_name': encoding.person.name,
            'duration': encoding.duration,
            'sample_rate': encoding.sample_rate,
            'embedding_dimension': len(encoding.embedding) if isinstance(encoding.embedding, list) else 256,
            'created_at': encoding.created_at.isoformat()
        }


class TrainingSerializer:
    """Serializa modelo ModelTraining"""
    
    @staticmethod
    def to_dict(training: ModelTraining) -> Dict[str, Any]:
        """Convierte ModelTraining a diccionario"""
        return {
            'id': training.id,
            'modality': training.modality,
            'training_date': training.training_date.isoformat(),
            'model_file': training.model_file,
            'classes_file': training.classes_file,
            'total_samples': training.total_samples,
            'num_classes': training.num_classes,
            'accuracy': training.accuracy,
            'val_accuracy': training.val_accuracy,
            'training_time_seconds': training.training_time,
            'is_active': training.is_active
        }
    
    @staticmethod
    def create_from_result(
        modality: str,
        model_file: str,
        classes_file: str,
        total_samples: int,
        num_classes: int,
        accuracy: float,
        val_accuracy: Optional[float] = None,
        training_time: float = 0,
        metadata: Optional[Dict] = None
    ) -> ModelTraining:
        """Crea y guarda nuevo registro de entrenamiento"""
        training = ModelTraining(
            modality=modality,
            model_file=model_file,
            classes_file=classes_file,
            total_samples=total_samples,
            num_classes=num_classes,
            accuracy=accuracy,
            val_accuracy=val_accuracy,
            training_time=training_time,
            is_active=True,
            metadata=metadata or {}
        )
        training.save()
        return training


class RecognitionLogSerializer:
    """Serializa modelo RecognitionLog"""
    
    @staticmethod
    def to_dict(log: RecognitionLog) -> Dict[str, Any]:
        """Convierte RecognitionLog a diccionario"""
        return {
            'id': log.id,
            'person_id': log.person.id if log.person else None,
            'person_name': log.person.name if log.person else 'Desconocido',
            'confidence_face': log.confidence_face,
            'confidence_voice': log.confidence_voice,
            'confidence_fusion': log.confidence_fusion,
            'success': log.success,
            'timestamp': log.timestamp.isoformat(),
            'ip_address': log.ip_address
        }
    
    @staticmethod
    def create_from_event(
        person: Optional[Person],
        confidence_face: Optional[float],
        confidence_voice: Optional[float],
        confidence_fusion: Optional[float],
        success: bool,
        ip_address: str = '',
        user_agent: str = '',
        metadata: Optional[Dict] = None
    ) -> RecognitionLog:
        """Crea y guarda log de reconocimiento"""
        log = RecognitionLog(
            person=person,
            confidence_face=confidence_face,
            confidence_voice=confidence_voice,
            confidence_fusion=confidence_fusion,
            success=success,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata=metadata or {}
        )
        log.save()
        return log
