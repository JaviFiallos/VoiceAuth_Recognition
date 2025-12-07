"""
Modelos Django ORM para el sistema de autenticación multimodal.

Modelos:
1. Person: Información básica de personas registradas
2. FaceEncoding: Embeddings faciales (FaceNet - 512 floats)
3. VoiceEncoding: Embeddings de voz (Resemblyzer - 256 floats)
4. VideoSample: Metadata de videos de registro
5. ModelTraining: Historial de entrenamientos de modelos
6. RecognitionLog: Logs de autenticaciones multimodales
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
import numpy as np
import json


class Person(models.Model):
    """
    Persona registrada en el sistema.
    Contiene información básica y metadata.
    """
    name = models.CharField(max_length=200, verbose_name="Nombre completo")
    email = models.EmailField(unique=True, verbose_name="Correo electrónico")
    department = models.CharField(max_length=100, blank=True, verbose_name="Departamento")
    is_active = models.BooleanField(default=True, verbose_name="Activo")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de registro")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Última actualización")
    
    class Meta:
        db_table = 'persons'
        verbose_name = 'Persona'
        verbose_name_plural = 'Personas'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['is_active', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.email})"
    
    def get_face_encodings_count(self):
        """Retorna el número de encodings faciales de esta persona"""
        return self.faceencoding_set.count()
    
    def get_voice_encodings_count(self):
        """Retorna el número de encodings de voz de esta persona"""
        return self.voiceencoding_set.count()


class FaceEncoding(models.Model):
    """
    Encoding facial de una persona.
    Almacena vector de 512 floats generado por FaceNet.
    """
    person = models.ForeignKey(Person, on_delete=models.CASCADE, verbose_name="Persona")
    embedding = models.JSONField(verbose_name="Embedding facial (512 floats)")
    quality_score = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        verbose_name="Score de calidad"
    )
    frame_number = models.IntegerField(default=0, verbose_name="Número de frame")
    metadata = models.JSONField(blank=True, null=True, verbose_name="Metadata adicional")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de creación")
    
    class Meta:
        db_table = 'face_encodings'
        verbose_name = 'Encoding Facial'
        verbose_name_plural = 'Encodings Faciales'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['person', '-created_at']),
            models.Index(fields=['quality_score']),
        ]
    
    def __str__(self):
        return f"FaceEncoding #{self.id} - {self.person.name} (Q: {self.quality_score:.2f})"
    
    def to_numpy(self):
        """Convierte embedding JSON a array NumPy"""
        if isinstance(self.embedding, str):
            return np.array(json.loads(self.embedding), dtype=np.float32)
        return np.array(self.embedding, dtype=np.float32)
    
    @classmethod
    def from_numpy(cls, person, embedding_array, quality_score=1.0, frame_number=0, metadata=None):
        """Crea instancia desde array NumPy"""
        if isinstance(embedding_array, np.ndarray):
            embedding_list = embedding_array.tolist()
        else:
            embedding_list = list(embedding_array)
        
        return cls(
            person=person,
            embedding=embedding_list,
            quality_score=quality_score,
            frame_number=frame_number,
            metadata=metadata or {}
        )


class VoiceEncoding(models.Model):
    """
    Encoding de voz de una persona.
    Almacena vector de 256 floats generado por Resemblyzer.
    """
    person = models.ForeignKey(Person, on_delete=models.CASCADE, verbose_name="Persona")
    embedding = models.JSONField(verbose_name="Embedding de voz (256 floats)")
    duration = models.FloatField(verbose_name="Duración del audio (segundos)")
    sample_rate = models.IntegerField(default=16000, verbose_name="Sample rate (Hz)")
    metadata = models.JSONField(blank=True, null=True, verbose_name="Metadata adicional")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de creación")
    
    class Meta:
        db_table = 'voice_encodings'
        verbose_name = 'Encoding de Voz'
        verbose_name_plural = 'Encodings de Voz'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['person', '-created_at']),
        ]
    
    def __str__(self):
        return f"VoiceEncoding #{self.id} - {self.person.name} ({self.duration:.1f}s)"
    
    def to_numpy(self):
        """Convierte embedding JSON a array NumPy"""
        if isinstance(self.embedding, str):
            return np.array(json.loads(self.embedding), dtype=np.float32)
        return np.array(self.embedding, dtype=np.float32)
    
    @classmethod
    def from_numpy(cls, person, embedding_array, duration, sample_rate=16000, metadata=None):
        """Crea instancia desde array NumPy"""
        if isinstance(embedding_array, np.ndarray):
            embedding_list = embedding_array.tolist()
        else:
            embedding_list = list(embedding_array)
        
        return cls(
            person=person,
            embedding=embedding_list,
            duration=duration,
            sample_rate=sample_rate,
            metadata=metadata or {}
        )


class VideoSample(models.Model):
    """
    Muestra de video de registro de una persona.
    Contiene metadata del video capturado.
    """
    person = models.ForeignKey(Person, on_delete=models.CASCADE, verbose_name="Persona")
    video_path = models.CharField(max_length=500, verbose_name="Ruta del video")
    duration = models.FloatField(verbose_name="Duración (segundos)")
    fps = models.FloatField(verbose_name="FPS")
    resolution = models.CharField(max_length=50, verbose_name="Resolución (WxH)")
    file_size = models.BigIntegerField(default=0, verbose_name="Tamaño (bytes)")
    metadata = models.JSONField(blank=True, null=True, verbose_name="Metadata adicional")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de creación")
    
    class Meta:
        db_table = 'video_samples'
        verbose_name = 'Muestra de Video'
        verbose_name_plural = 'Muestras de Video'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['person', '-created_at']),
        ]
    
    def __str__(self):
        return f"VideoSample #{self.id} - {self.person.name} ({self.duration:.1f}s)"


class ModelTraining(models.Model):
    """
    Historial de entrenamientos de modelos.
    Soporta modalidad facial y de voz.
    """
    MODALITY_CHOICES = [
        ('face', 'Facial'),
        ('voice', 'Voz'),
    ]
    
    modality = models.CharField(
        max_length=10,
        choices=MODALITY_CHOICES,
        verbose_name="Modalidad"
    )
    training_date = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de entrenamiento")
    model_file = models.CharField(max_length=500, verbose_name="Archivo del modelo (.h5)")
    classes_file = models.CharField(max_length=500, verbose_name="Archivo de clases (.npy)")
    accuracy = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        verbose_name="Precisión"
    )
    val_accuracy = models.FloatField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        verbose_name="Precisión de validación"
    )
    num_classes = models.IntegerField(verbose_name="Número de clases")
    total_samples = models.IntegerField(default=0, verbose_name="Total de muestras")
    training_time = models.FloatField(default=0, verbose_name="Tiempo de entrenamiento (segundos)")
    is_active = models.BooleanField(default=True, verbose_name="Modelo activo")
    metadata = models.JSONField(blank=True, null=True, verbose_name="Metadata adicional")
    
    class Meta:
        db_table = 'model_trainings'
        verbose_name = 'Entrenamiento de Modelo'
        verbose_name_plural = 'Entrenamientos de Modelos'
        ordering = ['-training_date']
        indexes = [
            models.Index(fields=['modality', 'is_active', '-training_date']),
        ]
    
    def __str__(self):
        return f"{self.get_modality_display()} - {self.training_date.strftime('%Y-%m-%d %H:%M')} (Acc: {self.accuracy:.1%})"
    
    def save(self, *args, **kwargs):
        """Al activar un modelo, desactiva los demás de la misma modalidad"""
        if self.is_active:
            ModelTraining.objects.filter(
                modality=self.modality,
                is_active=True
            ).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)


class RecognitionLog(models.Model):
    """
    Log de eventos de reconocimiento/autenticación.
    Registra intentos exitosos y fallidos con confianzas multimodales.
    """
    person = models.ForeignKey(
        Person,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Persona reconocida"
    )
    confidence_face = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        verbose_name="Confianza facial"
    )
    confidence_voice = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        verbose_name="Confianza de voz"
    )
    confidence_fusion = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        verbose_name="Confianza fusionada"
    )
    success = models.BooleanField(verbose_name="Autenticación exitosa")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Fecha y hora")
    ip_address = models.GenericIPAddressField(blank=True, null=True, verbose_name="Dirección IP")
    user_agent = models.TextField(blank=True, verbose_name="User Agent")
    metadata = models.JSONField(blank=True, null=True, verbose_name="Metadata adicional")
    
    class Meta:
        db_table = 'recognition_logs'
        verbose_name = 'Log de Reconocimiento'
        verbose_name_plural = 'Logs de Reconocimiento'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['person', '-timestamp']),
            models.Index(fields=['success', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
    
    def __str__(self):
        status = "✅" if self.success else "❌"
        person_name = self.person.name if self.person else "Desconocido"
        return f"{status} {person_name} - {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"

# Esquema MongoDB: persons
# {
#     '_id': ObjectId,
#     'name': str,
#     'email': str,
#     'department': str,
#     'is_active': bool,
#     'created_at': datetime,
#     'total_encodings': int,
#     'total_samples': int
# }

# Esquema MongoDB: face_encodings
# {
#     '_id': ObjectId,
#     'person_name': str,
#     'email': str,
#     'empresa': str,
#     'face_encodings': [[float]] (lista de listas de 128 valores),
#     'sample_images': [str] (rutas a imágenes de muestra),
#     'timestamp': float,
#     'registration_date': datetime,
#     'total_encodings': int,
#     'total_samples': int,
#     'encoding_dimension': int (128),
#     'extraction_method': str,
#     'status': str,
#     'capture_date': datetime
# }

# Esquema MongoDB: model_trainings
# {
#     '_id': ObjectId,
#     'training_date': datetime,
#     'model_file': str,
#     'classes_file': str,
#     'total_samples': int,
#     'num_classes': int,
#     'final_accuracy': float,
#     'final_val_accuracy': float,
#     'training_time_seconds': float,
#     'is_active': bool
# }

# Esquema MongoDB: recognition_logs
# {
#     '_id': ObjectId,
#     'person_id': str,
#     'person_name': str,
#     'confidence': float,
#     'timestamp': datetime,
#     'event_type': str ('login', 'recognition', etc.),
#     'ip_address': str
# }
