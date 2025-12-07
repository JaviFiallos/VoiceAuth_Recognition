#!/usr/bin/env python3
"""
Script de Verificación de Dependencias
Sistema Multimodal de Autenticación con Video y Voz
"""

import sys

def check_dependency(name, import_statement):
    """Verifica si una dependencia está instalada correctamente."""
    try:
        exec(import_statement)
        print(f"✅ {name:30} OK")
        return True
    except ImportError as e:
        print(f"❌ {name:30} FALTA - {str(e)}")
        return False
    except Exception as e:
        print(f"⚠️  {name:30} ERROR - {str(e)}")
        return False

def main():
    print("\n" + "="*70)
    print("   VERIFICACIÓN DE DEPENDENCIAS - SISTEMA MULTIMODAL")
    print("="*70 + "\n")
    
    dependencies = [
        # Framework Web
        ("Django", "import django"),
        
        # Base de Datos
        ("psycopg2 (PostgreSQL)", "import psycopg2"),
        
        # Computer Vision
        ("OpenCV", "import cv2"),
        ("Pillow", "from PIL import Image"),
        
        # Deep Learning
        ("TensorFlow", "import tensorflow as tf"),
        ("scikit-learn", "import sklearn"),
        ("NumPy", "import numpy"),
        ("SciPy", "import scipy"),
        
        # Face Recognition
        ("PyTorch", "import torch"),
        ("torchvision", "import torchvision"),
        ("facenet-pytorch", "from facenet_pytorch import MTCNN, InceptionResnetV1"),
        
        # Audio Processing
        ("librosa", "import librosa"),
        ("soundfile", "import soundfile"),
        ("noisereduce", "import noisereduce"),
        ("pydub", "from pydub import AudioSegment"),
        ("resemblyzer", "from resemblyzer import VoiceEncoder, preprocess_wav"),
        
        # Video Processing
        ("moviepy", "import moviepy"),
        ("ffmpeg-python", "import ffmpeg"),
    ]
    
    results = []
    for name, import_stmt in dependencies:
        results.append(check_dependency(name, import_stmt))
    
    print("\n" + "="*70)
    success_count = sum(results)
    total_count = len(results)
    print(f"   RESULTADO: {success_count}/{total_count} dependencias OK")
    
    if success_count == total_count:
        print("   ✅ TODAS LAS DEPENDENCIAS INSTALADAS CORRECTAMENTE")
    else:
        print("   ⚠️  FALTAN DEPENDENCIAS - Instalar con:")
        print("   pip install -r requirements.txt")
    
    print("="*70 + "\n")
    
    # Información adicional
    if success_count == total_count:
        print("ℹ️  Versiones instaladas:")
        try:
            import django
            print(f"   Django: {django.get_version()}")
        except: pass
        
        try:
            import tensorflow as tf
            print(f"   TensorFlow: {tf.__version__}")
        except: pass
        
        try:
            import torch
            print(f"   PyTorch: {torch.__version__}")
        except: pass
        
        try:
            import cv2
            print(f"   OpenCV: {cv2.__version__}")
        except: pass
    
    return 0 if success_count == total_count else 1

if __name__ == "__main__":
    sys.exit(main())
