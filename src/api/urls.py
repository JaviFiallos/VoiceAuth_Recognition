"""
URLs del módulo API.
APIs REST para reconocimiento, registro y gestión de datos.
"""
from django.urls import path
from . import views

urlpatterns = [
    # ========== APIs ACTIVAS - Multimodales con PostgreSQL ==========
    
    # API de upload de video de registro (10 segundos con audio)
    path('upload-video/', views.api_upload_video_registration, name='api_upload_video_registration'),
    
    # API de upload de video de login (5 segundos con audio)
    path('upload-video-login/', views.api_upload_video_login, name='api_upload_video_login'),
    
    # ========== APIs Legacy Eliminadas ==========
    # Las siguientes endpoints fueron eliminados (usaban MongoDB):
    # - recognize-login/
    # - recognize-realtime/
    # - process-frame/
    # - register-complete/
    # - dashboard-stats/
    # - persons/
    # - delete-person/
    #
    # Ver src/api/views.py.BACKUP_MONGO para código original
]
