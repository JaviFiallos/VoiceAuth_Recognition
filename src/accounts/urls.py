"""
URLs del módulo de cuentas (accounts).
Vistas HTML: login, registro, dashboard, entrenamiento, reconocimiento.
"""
from django.urls import path
from . import views

urlpatterns = [
    # Página principal (login)
    path('', views.login_view, name='login'),
    
    # Registro de personas
    path('register/', views.register_page, name='register'),
    
    # Dashboard principal
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Entrenamiento del modelo
    path('train/', views.train_model_view, name='train_model'),
    
    # Reconocimiento en tiempo real
    path('recognition/', views.recognition_view, name='recognition'),
    
    # Cerrar sesión
    path('logout/', views.logout_view, name='logout'),
]
