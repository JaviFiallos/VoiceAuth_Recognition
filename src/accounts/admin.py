"""
Configuración del Django Admin para el módulo de cuentas.
Proporciona interfaces visuales para gestionar todos los modelos.
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import Person, FaceEncoding, VoiceEncoding, VideoSample, ModelTraining, RecognitionLog


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    """Admin para modelo Person"""
    list_display = ['id', 'name', 'email', 'department', 'is_active', 'face_count', 'voice_count', 'created_at']
    list_filter = ['is_active', 'department', 'created_at']
    search_fields = ['name', 'email', 'department']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Información Personal', {
            'fields': ('name', 'email', 'department')
        }),
        ('Estado', {
            'fields': ('is_active',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def face_count(self, obj):
        """Muestra número de encodings faciales"""
        count = obj.get_face_encodings_count()
        return format_html('<span style="font-weight: bold;">{}</span>', count)
    face_count.short_description = 'Encodings Faciales'
    
    def voice_count(self, obj):
        """Muestra número de encodings de voz"""
        count = obj.get_voice_encodings_count()
        return format_html('<span style="font-weight: bold;">{}</span>', count)
    voice_count.short_description = 'Encodings de Voz'


@admin.register(FaceEncoding)
class FaceEncodingAdmin(admin.ModelAdmin):
    """Admin para modelo FaceEncoding"""
    list_display = ['id', 'person', 'quality_score', 'frame_number', 'embedding_size', 'created_at']
    list_filter = ['quality_score', 'created_at']
    search_fields = ['person__name', 'person__email']
    readonly_fields = ['created_at', 'embedding_preview']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Información', {
            'fields': ('person', 'quality_score', 'frame_number')
        }),
        ('Embedding', {
            'fields': ('embedding_preview', 'embedding', 'metadata'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def embedding_size(self, obj):
        """Muestra dimensión del embedding"""
        try:
            size = len(obj.embedding) if isinstance(obj.embedding, list) else len(obj.to_numpy())
            return format_html('<span style="color: green;">{} dims</span>', size)
        except:
            return '❌ Error'
    embedding_size.short_description = 'Dimensión'
    
    def embedding_preview(self, obj):
        """Muestra preview del embedding"""
        try:
            arr = obj.to_numpy()
            preview = f"[{arr[0]:.4f}, {arr[1]:.4f}, ..., {arr[-1]:.4f}]"
            return format_html('<code>{}</code>', preview)
        except:
            return '❌ Error al cargar'
    embedding_preview.short_description = 'Preview del Embedding'


@admin.register(VoiceEncoding)
class VoiceEncodingAdmin(admin.ModelAdmin):
    """Admin para modelo VoiceEncoding"""
    list_display = ['id', 'person', 'duration', 'sample_rate', 'embedding_size', 'created_at']
    list_filter = ['sample_rate', 'created_at']
    search_fields = ['person__name', 'person__email']
    readonly_fields = ['created_at', 'embedding_preview']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Información', {
            'fields': ('person', 'duration', 'sample_rate')
        }),
        ('Embedding', {
            'fields': ('embedding_preview', 'embedding', 'metadata'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def embedding_size(self, obj):
        """Muestra dimensión del embedding"""
        try:
            size = len(obj.embedding) if isinstance(obj.embedding, list) else len(obj.to_numpy())
            return format_html('<span style="color: blue;">{} dims</span>', size)
        except:
            return '❌ Error'
    embedding_size.short_description = 'Dimensión'
    
    def embedding_preview(self, obj):
        """Muestra preview del embedding"""
        try:
            arr = obj.to_numpy()
            preview = f"[{arr[0]:.4f}, {arr[1]:.4f}, ..., {arr[-1]:.4f}]"
            return format_html('<code>{}</code>', preview)
        except:
            return '❌ Error al cargar'
    embedding_preview.short_description = 'Preview del Embedding'


@admin.register(VideoSample)
class VideoSampleAdmin(admin.ModelAdmin):
    """Admin para modelo VideoSample"""
    list_display = ['id', 'person', 'duration', 'fps', 'resolution', 'file_size_mb', 'created_at']
    list_filter = ['created_at']
    search_fields = ['person__name', 'person__email', 'video_path']
    readonly_fields = ['created_at', 'file_size_mb']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Información', {
            'fields': ('person', 'video_path')
        }),
        ('Propiedades de Video', {
            'fields': ('duration', 'fps', 'resolution', 'file_size', 'file_size_mb')
        }),
        ('Metadata', {
            'fields': ('metadata', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def file_size_mb(self, obj):
        """Muestra tamaño en MB"""
        size_mb = obj.file_size / (1024 * 1024)
        return format_html('<span>{:.2f} MB</span>', size_mb)
    file_size_mb.short_description = 'Tamaño'


@admin.register(ModelTraining)
class ModelTrainingAdmin(admin.ModelAdmin):
    """Admin para modelo ModelTraining"""
    list_display = ['id', 'modality_badge', 'training_date', 'accuracy_display', 'num_classes', 'total_samples', 'training_time_display', 'is_active_badge']
    list_filter = ['modality', 'is_active', 'training_date']
    search_fields = ['model_file', 'classes_file']
    readonly_fields = ['training_date', 'training_time_display']
    ordering = ['-training_date']
    
    fieldsets = (
        ('Información del Modelo', {
            'fields': ('modality', 'is_active')
        }),
        ('Archivos', {
            'fields': ('model_file', 'classes_file')
        }),
        ('Métricas', {
            'fields': ('accuracy', 'val_accuracy', 'num_classes', 'total_samples', 'training_time', 'training_time_display')
        }),
        ('Metadata', {
            'fields': ('metadata', 'training_date'),
            'classes': ('collapse',)
        }),
    )
    
    def modality_badge(self, obj):
        """Badge con color según modalidad"""
        colors = {'face': 'green', 'voice': 'blue'}
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            colors.get(obj.modality, 'gray'),
            obj.get_modality_display()
        )
    modality_badge.short_description = 'Modalidad'
    
    def accuracy_display(self, obj):
        """Muestra accuracy con color"""
        color = 'green' if obj.accuracy >= 0.9 else 'orange' if obj.accuracy >= 0.7 else 'red'
        return format_html('<span style="color: {}; font-weight: bold;">{:.1%}</span>', color, obj.accuracy)
    accuracy_display.short_description = 'Precisión'
    
    def training_time_display(self, obj):
        """Muestra tiempo de entrenamiento formateado"""
        if obj.training_time < 60:
            return format_html('{:.1f}s', obj.training_time)
        else:
            minutes = obj.training_time / 60
            return format_html('{:.1f} min', minutes)
    training_time_display.short_description = 'Tiempo'
    
    def is_active_badge(self, obj):
        """Badge de estado activo"""
        if obj.is_active:
            return format_html('<span style="color: green; font-weight: bold;">✅ Activo</span>')
        return format_html('<span style="color: gray;">⚪ Inactivo</span>')
    is_active_badge.short_description = 'Estado'


@admin.register(RecognitionLog)
class RecognitionLogAdmin(admin.ModelAdmin):
    """Admin para modelo RecognitionLog"""
    list_display = ['id', 'status_icon', 'person', 'confidence_face_display', 'confidence_voice_display', 'confidence_fusion_display', 'timestamp', 'ip_address']
    list_filter = ['success', 'timestamp']
    search_fields = ['person__name', 'person__email', 'ip_address']
    readonly_fields = ['timestamp', 'confidence_face_display', 'confidence_voice_display', 'confidence_fusion_display']
    ordering = ['-timestamp']
    date_hierarchy = 'timestamp'
    
    fieldsets = (
        ('Resultado', {
            'fields': ('person', 'success')
        }),
        ('Confianzas', {
            'fields': ('confidence_face', 'confidence_face_display', 'confidence_voice', 'confidence_voice_display', 'confidence_fusion', 'confidence_fusion_display')
        }),
        ('Información de Conexión', {
            'fields': ('ip_address', 'user_agent'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('metadata', 'timestamp'),
            'classes': ('collapse',)
        }),
    )
    
    def status_icon(self, obj):
        """Icono de estado"""
        if obj.success:
            return format_html('<span style="font-size: 20px;">✅</span>')
        return format_html('<span style="font-size: 20px;">❌</span>')
    status_icon.short_description = 'Estado'
    
    def confidence_face_display(self, obj):
        """Muestra confianza facial con color"""
        if obj.confidence_face is None:
            return '-'
        color = 'green' if obj.confidence_face >= 0.85 else 'orange' if obj.confidence_face >= 0.7 else 'red'
        return format_html('<span style="color: {}; font-weight: bold;">{:.1%}</span>', color, obj.confidence_face)
    confidence_face_display.short_description = 'Confianza Facial'
    
    def confidence_voice_display(self, obj):
        """Muestra confianza de voz con color"""
        if obj.confidence_voice is None:
            return '-'
        color = 'green' if obj.confidence_voice >= 0.8 else 'orange' if obj.confidence_voice >= 0.6 else 'red'
        return format_html('<span style="color: {}; font-weight: bold;">{:.1%}</span>', color, obj.confidence_voice)
    confidence_voice_display.short_description = 'Confianza Voz'
    
    def confidence_fusion_display(self, obj):
        """Muestra confianza fusionada con color"""
        if obj.confidence_fusion is None:
            return '-'
        color = 'green' if obj.confidence_fusion >= 0.85 else 'orange' if obj.confidence_fusion >= 0.7 else 'red'
        return format_html('<span style="color: {}; font-weight: bold;">{:.1%}</span>', color, obj.confidence_fusion)
    confidence_fusion_display.short_description = 'Confianza Fusión'
