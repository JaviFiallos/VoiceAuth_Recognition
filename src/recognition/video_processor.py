"""
Procesador de videos para separación de streams (video/audio).
Extrae frames y audio de videos para procesamiento multimodal.
"""
import os
from datetime import datetime
from typing import Dict, List, Any
import numpy as np
import cv2
from moviepy import VideoFileClip
from django.conf import settings


class VideoProcessor:
    """
    Procesador de videos que separa streams de video y audio.
    Extrae frames individuales y archivos de audio para procesamiento posterior.
    """
    
    def __init__(self):
        """Inicializa el procesador de video"""
        # Crear directorios necesarios
        self.frames_dir = os.path.join(settings.MEDIA_ROOT, 'frames')
        self.audio_dir = os.path.join(settings.MEDIA_ROOT, 'audio')
        
        os.makedirs(self.frames_dir, exist_ok=True)
        os.makedirs(self.audio_dir, exist_ok=True)
        
        print("✅ VideoProcessor inicializado")
    
    def process_video(self, video_path: str, person_name: str = None) -> Dict[str, Any]:
        """
        Procesa un video completo separando streams de video y audio.
        
        Args:
            video_path: Ruta absoluta al archivo de video
            person_name: Nombre de la persona (opcional, para organizar archivos)
        
        Returns:
            Diccionario con:
                - audio_path: Ruta al archivo de audio extraído
                - frame_paths: Lista de rutas a frames guardados
                - frames: Lista de frames como arrays numpy (opcional)
                - duration: Duración del video en segundos
                - fps: Frames por segundo del video original
                - resolution: Tupla (width, height)
                - num_frames: Número total de frames extraídos
        
        Raises:
            FileNotFoundError: Si el video no existe
            ValueError: Si el video no se puede procesar
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video no encontrado: {video_path}")
        
        try:
            print(f"🎬 Procesando video: {video_path}")
            
            # Cargar video con MoviePy
            video_clip = VideoFileClip(video_path)
            
            # Extraer metadata
            duration = video_clip.duration
            fps = video_clip.fps
            resolution = (video_clip.w, video_clip.h)
            
            print(f"   Duración: {duration:.2f}s | FPS: {fps} | Resolución: {resolution[0]}x{resolution[1]}")
            
            # 1. Extraer audio
            audio_path = self._extract_audio(video_clip, video_path, person_name)
            
            # 2. Extraer frames (1 cada 0.5 segundos = 2 fps)
            frame_data = self._extract_frames(video_clip, video_path, person_name, target_fps=2)
            
            # Cerrar video
            video_clip.close()
            
            result = {
                'audio_path': audio_path,
                'frame_paths': frame_data['paths'],
                'frames': frame_data['arrays'],
                'duration': duration,
                'fps': fps,
                'resolution': resolution,
                'num_frames': len(frame_data['paths'])
            }
            
            print(f"✅ Video procesado: {len(frame_data['paths'])} frames + audio")
            
            return result
            
        except Exception as e:
            print(f"❌ Error procesando video: {e}")
            raise ValueError(f"No se pudo procesar el video: {str(e)}")
    
    def _extract_audio(self, video_clip: VideoFileClip, video_path: str, person_name: str = None) -> str:
        """
        Extrae el stream de audio del video.
        
        Args:
            video_clip: Clip de video de MoviePy
            video_path: Ruta original del video
            person_name: Nombre de la persona (opcional)
        
        Returns:
            Ruta al archivo de audio guardado (.wav)
        """
        try:
            # Generar nombre de archivo
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            video_basename = os.path.splitext(os.path.basename(video_path))[0]
            
            if person_name:
                audio_filename = f"{person_name.replace(' ', '_')}_{timestamp}.wav"
            else:
                audio_filename = f"{video_basename}_{timestamp}.wav"
            
            audio_path = os.path.join(self.audio_dir, audio_filename)
            
            # Extraer audio si existe
            if video_clip.audio is not None:
                video_clip.audio.write_audiofile(
                    audio_path,
                    codec='pcm_s16le',  # WAV sin compresión
                    fps=16000,  # Resemblyzer requiere 16kHz
                    nbytes=2,
                    logger=None
                )
                print(f"   ✓ Audio extraído: {audio_filename}")
            else:
                print(f"   ⚠ Video sin audio, creando archivo vacío")
                # Crear archivo vacío como indicador
                open(audio_path, 'a').close()
            
            return audio_path
            
        except Exception as e:
            print(f"   ❌ Error extrayendo audio: {e}")
            raise
    
    def _extract_frames(
        self,
        video_clip: VideoFileClip,
        video_path: str,
        person_name: str = None,
        target_fps: float = 2.0
    ) -> Dict[str, List]:
        """
        Extrae frames del video a intervalos regulares.
        
        Args:
            video_clip: Clip de video de MoviePy
            video_path: Ruta original del video
            person_name: Nombre de la persona (opcional)
            target_fps: Frames por segundo a extraer (default: 2 = 1 frame cada 0.5s)
        
        Returns:
            Diccionario con:
                - paths: Lista de rutas a frames guardados
                - arrays: Lista de frames como arrays numpy (BGR)
        """
        try:
            # Crear directorio para frames de este video
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            video_basename = os.path.splitext(os.path.basename(video_path))[0]
            
            if person_name:
                frames_subdir = f"{person_name.replace(' ', '_')}_{timestamp}"
            else:
                frames_subdir = f"{video_basename}_{timestamp}"
            
            frames_dir = os.path.join(self.frames_dir, frames_subdir)
            os.makedirs(frames_dir, exist_ok=True)
            
            frame_paths = []
            frame_arrays = []
            
            # Calcular intervalo de tiempo entre frames
            interval = 1.0 / target_fps  # 0.5 segundos si target_fps=2
            
            # Iterar sobre el video extrayendo frames
            current_time = 0.0
            frame_count = 0
            
            while current_time < video_clip.duration:
                try:
                    # Obtener frame en este timestamp
                    frame_rgb = video_clip.get_frame(current_time)
                    
                    # Convertir de RGB (MoviePy) a BGR (OpenCV)
                    frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
                    
                    # Guardar frame
                    frame_filename = f"frame_{frame_count:03d}.jpg"
                    frame_path = os.path.join(frames_dir, frame_filename)
                    cv2.imwrite(frame_path, frame_bgr)
                    
                    frame_paths.append(frame_path)
                    frame_arrays.append(frame_bgr)
                    
                    frame_count += 1
                    current_time += interval
                    
                except Exception as e:
                    print(f"   ⚠ Error en frame {frame_count} (t={current_time:.2f}s): {e}")
                    current_time += interval
                    continue
            
            print(f"   ✓ {len(frame_paths)} frames extraídos en {frames_subdir}/")
            
            return {
                'paths': frame_paths,
                'arrays': frame_arrays
            }
            
        except Exception as e:
            print(f"   ❌ Error extrayendo frames: {e}")
            raise
    
    def extract_single_frame(self, video_path: str, time_seconds: float = 0.5) -> np.ndarray:
        """
        Extrae un único frame del video en un tiempo específico.
        Útil para obtener thumbnail o frame representativo.
        
        Args:
            video_path: Ruta al video
            time_seconds: Tiempo en segundos donde extraer el frame
        
        Returns:
            Frame como array numpy BGR
        """
        try:
            video_clip = VideoFileClip(video_path)
            
            # Asegurar que el tiempo está dentro del rango
            time_seconds = min(time_seconds, video_clip.duration - 0.1)
            
            frame_rgb = video_clip.get_frame(time_seconds)
            frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
            
            video_clip.close()
            
            return frame_bgr
            
        except Exception as e:
            print(f"❌ Error extrayendo frame único: {e}")
            raise
    
    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """
        Obtiene información básica del video sin procesarlo completamente.
        
        Args:
            video_path: Ruta al video
        
        Returns:
            Diccionario con metadata del video
        """
        try:
            video_clip = VideoFileClip(video_path)
            
            info = {
                'duration': video_clip.duration,
                'fps': video_clip.fps,
                'resolution': (video_clip.w, video_clip.h),
                'has_audio': video_clip.audio is not None,
                'size_bytes': os.path.getsize(video_path),
                'size_mb': os.path.getsize(video_path) / (1024 * 1024)
            }
            
            video_clip.close()
            
            return info
            
        except Exception as e:
            print(f"❌ Error obteniendo info del video: {e}")
            raise
