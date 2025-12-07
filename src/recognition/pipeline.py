"""
Pipeline multimodal para procesamiento de video + audio.
Orquesta detección facial, embeddings FaceNet, procesamiento de voz y almacenamiento en Django ORM.
"""
import os
from typing import Dict, List, Any, Optional
import numpy as np

from .video_processor import VideoProcessor
from .audio_processor import AudioProcessor
from .detector import FaceDetector
from .encoder import FaceEncoder

# Imports de Django ORM
from src.accounts.models import Person, FaceEncoding, VoiceEncoding, VideoSample


class MultimodalPipeline:
    """
    Pipeline completo de procesamiento multimodal (rostro + voz).
    Reemplaza FaceRecognitionPipeline con capacidades de video y audio.
    """
    
    def __init__(self):
        """Inicializa todos los componentes del pipeline multimodal"""
        print("🚀 Iniciando MultimodalPipeline...")
        
        self.video_processor = VideoProcessor()
        self.audio_processor = AudioProcessor()
        self.face_detector = FaceDetector()
        self.face_encoder = FaceEncoder()
        
        print("✅ MultimodalPipeline inicializado completamente")
    
    def process_registration_video(
        self,
        video_path: str,
        person_name: str,
        person_email: str = '',
        person_department: str = ''
    ) -> Dict[str, Any]:
        """
        Procesa video de registro para extraer embeddings faciales y de voz.
        Guarda todo en la base de datos PostgreSQL usando Django ORM.
        
        Args:
            video_path: Ruta al video de registro
            person_name: Nombre completo de la persona
            person_email: Email (opcional)
            person_department: Departamento (opcional)
        
        Returns:
            Diccionario con resultado del procesamiento:
                - success: bool
                - person_id: int (ID del Person en BD)
                - face_encodings_count: int
                - voice_encodings_count: int
                - video_sample_id: int
                - message: str
        
        Proceso:
            1. Separar video en frames + audio
            2. Por cada frame: detectar rostros → embeddings faciales
            3. Limpiar audio → embedding de voz
            4. Guardar en BD:
               - Person
               - FaceEncoding (múltiples)
               - VoiceEncoding
               - VideoSample
        """
        try:
            print(f"\n{'='*60}")
            print(f"📹 PROCESANDO VIDEO DE REGISTRO")
            print(f"   Persona: {person_name}")
            print(f"   Video: {os.path.basename(video_path)}")
            print(f"{'='*60}\n")
            
            # 1. Verificar si la persona ya existe
            person, created = Person.objects.get_or_create(
                email=person_email if person_email else f"{person_name.replace(' ', '_')}@temp.local",
                defaults={
                    'name': person_name,
                    'department': person_department,
                    'is_active': True
                }
            )
            
            if not created:
                print(f"⚠ Persona ya existe en BD (ID: {person.id})")
            else:
                print(f"✓ Nueva persona creada en BD (ID: {person.id})")
            
            # 2. Procesar video (separar streams)
            video_data = self.video_processor.process_video(video_path, person_name)
            
            frames = video_data['frames']
            audio_path = video_data['audio_path']
            
            print(f"\n📊 Resumen del video:")
            print(f"   Frames extraídos: {len(frames)}")
            print(f"   Duración: {video_data['duration']:.2f}s")
            print(f"   Resolución: {video_data['resolution']}")
            
            # 3. Procesar frames → Embeddings faciales
            print(f"\n👤 Procesando embeddings faciales...")
            
            face_embeddings_created = 0
            face_embeddings_data = []
            
            for frame_idx, frame in enumerate(frames):
                # Detectar y alinear rostros
                aligned_faces = self.face_detector.detect_and_align_faces(frame)
                
                if not aligned_faces:
                    print(f"   Frame {frame_idx}: Sin rostros detectados")
                    continue
                
                # Tomar primer rostro (asumimos un solo usuario en registro)
                face_aligned = aligned_faces[0]
                
                # Extraer embedding con FaceNet
                embedding = self.face_encoder.extract_face_embedding(face_aligned)
                
                if embedding is not None:
                    # Calcular quality score (basado en nitidez/contraste)
                    quality_score = self._calculate_face_quality(frame)
                    
                    face_embeddings_data.append({
                        'embedding': embedding,
                        'quality_score': quality_score,
                        'frame_number': frame_idx
                    })
                    
                    print(f"   Frame {frame_idx}: Embedding extraído (Q: {quality_score:.2f})")
            
            # Guardar embeddings faciales en BD
            for emb_data in face_embeddings_data:
                face_enc = FaceEncoding.from_numpy(
                    person=person,
                    embedding_array=emb_data['embedding'],
                    quality_score=emb_data['quality_score'],
                    frame_number=emb_data['frame_number']
                )
                face_enc.save()
                face_embeddings_created += 1
            
            print(f"\n✅ {face_embeddings_created} embeddings faciales guardados en BD")
            
            # 4. Procesar audio → Embedding de voz
            print(f"\n🎤 Procesando embedding de voz...")
            
            voice_embeddings_created = 0
            
            try:
                # Validar calidad del audio
                audio_quality = self.audio_processor.validate_audio_quality(audio_path)
                
                if not audio_quality['is_valid']:
                    print(f"   ⚠ Audio con problemas de calidad:")
                    for warning in audio_quality['warnings']:
                        print(f"     - {warning}")
                
                # Extraer embedding de voz
                voice_embedding = self.audio_processor.extract_voice_embedding(audio_path)
                
                # Guardar en BD
                voice_enc = VoiceEncoding.from_numpy(
                    person=person,
                    embedding_array=voice_embedding,
                    duration=audio_quality['duration'],
                    sample_rate=self.audio_processor.sample_rate,
                    metadata={
                        'snr': audio_quality['snr'],
                        'quality_score': audio_quality['quality_score'],
                        'voice_ratio': audio_quality['voice_ratio']
                    }
                )
                voice_enc.save()
                voice_embeddings_created += 1
                
                print(f"✅ Embedding de voz guardado en BD")
                
            except Exception as e:
                print(f"❌ Error procesando audio: {e}")
            
            # 5. Guardar metadata del video
            video_sample = VideoSample(
                person=person,
                video_path=video_path,
                duration=video_data['duration'],
                fps=video_data['fps'],
                resolution=f"{video_data['resolution'][0]}x{video_data['resolution'][1]}",
                file_size=os.path.getsize(video_path),
                metadata={
                    'num_frames_extracted': video_data['num_frames'],
                    'audio_path': audio_path
                }
            )
            video_sample.save()
            
            print(f"✅ Metadata de video guardada en BD (ID: {video_sample.id})")
            
            # Resultado final
            result = {
                'success': True,
                'person_id': person.id,
                'person_name': person.name,
                'face_encodings_count': face_embeddings_created,
                'voice_encodings_count': voice_embeddings_created,
                'video_sample_id': video_sample.id,
                'message': f'Registro completado: {face_embeddings_created} face + {voice_embeddings_created} voice embeddings'
            }
            
            print(f"\n{'='*60}")
            print(f"✅ REGISTRO COMPLETADO EXITOSAMENTE")
            print(f"   Person ID: {person.id}")
            print(f"   Face embeddings: {face_embeddings_created}")
            print(f"   Voice embeddings: {voice_embeddings_created}")
            print(f"{'='*60}\n")
            
            return result
            
        except Exception as e:
            print(f"\n❌ Error en process_registration_video: {e}")
            import traceback
            print(traceback.format_exc())
            
            return {
                'success': False,
                'message': f'Error procesando video: {str(e)}'
            }
    
    def process_login_video(
        self,
        video_path: str
    ) -> Dict[str, Any]:
        """
        Procesa video de login para extraer embeddings y preparar para autenticación.
        NO realiza autenticación, solo extrae features.
        
        Args:
            video_path: Ruta al video de login
        
        Returns:
            Diccionario con:
                - success: bool
                - face_embeddings: List[np.ndarray] (múltiples frames)
                - voice_embedding: np.ndarray
                - face_embedding_avg: np.ndarray (promedio de todos los frames)
                - message: str
        
        Nota: La autenticación (comparación con BD) se hace en recognizer.py
        """
        try:
            print(f"\n{'='*60}")
            print(f"🔐 PROCESANDO VIDEO DE LOGIN")
            print(f"   Video: {os.path.basename(video_path)}")
            print(f"{'='*60}\n")
            
            # 1. Procesar video
            video_data = self.video_processor.process_video(video_path)
            
            frames = video_data['frames']
            audio_path = video_data['audio_path']
            
            print(f"   Frames: {len(frames)} | Duración: {video_data['duration']:.2f}s")
            
            # 2. Extraer embeddings faciales de todos los frames
            print(f"\n👤 Extrayendo embeddings faciales...")
            
            face_embeddings = []
            
            for frame_idx, frame in enumerate(frames):
                aligned_faces = self.face_detector.detect_and_align_faces(frame)
                
                if not aligned_faces:
                    continue
                
                # Tomar primer rostro
                face_aligned = aligned_faces[0]
                embedding = self.face_encoder.extract_face_embedding(face_aligned)
                
                if embedding is not None:
                    face_embeddings.append(embedding)
            
            if not face_embeddings:
                print(f"❌ No se detectaron rostros en el video")
                return {
                    'success': False,
                    'message': 'No se detectaron rostros en el video'
                }
            
            # Calcular embedding promedio (más robusto que uno solo)
            face_embedding_avg = np.mean(face_embeddings, axis=0)
            face_embedding_avg = face_embedding_avg / np.linalg.norm(face_embedding_avg)  # Re-normalizar
            
            print(f"✅ {len(face_embeddings)} embeddings faciales extraídos")
            print(f"   Promedio calculado para robustez")
            
            # 3. Extraer embedding de voz
            print(f"\n🎤 Extrayendo embedding de voz...")
            
            voice_embedding = None
            
            try:
                voice_embedding = self.audio_processor.extract_voice_embedding(audio_path)
                print(f"✅ Embedding de voz extraído")
                
            except Exception as e:
                print(f"⚠ Error extrayendo voz: {e}")
            
            result = {
                'success': True,
                'face_embeddings': face_embeddings,
                'face_embedding_avg': face_embedding_avg,
                'voice_embedding': voice_embedding,
                'num_frames_processed': len(frames),
                'num_faces_detected': len(face_embeddings),
                'message': f'Features extraídos: {len(face_embeddings)} face + {"1" if voice_embedding is not None else "0"} voice'
            }
            
            print(f"\n{'='*60}")
            print(f"✅ FEATURES EXTRAÍDOS PARA LOGIN")
            print(f"   Face embeddings: {len(face_embeddings)}")
            print(f"   Voice embedding: {'Sí' if voice_embedding is not None else 'No'}")
            print(f"{'='*60}\n")
            
            return result
            
        except Exception as e:
            print(f"\n❌ Error en process_login_video: {e}")
            import traceback
            print(traceback.format_exc())
            
            return {
                'success': False,
                'message': f'Error procesando video: {str(e)}'
            }
    
    def _calculate_face_quality(self, frame: np.ndarray) -> float:
        """
        Calcula score de calidad de un frame (nitidez/contraste).
        
        Args:
            frame: Frame BGR de OpenCV
        
        Returns:
            Score de calidad entre 0 y 1
        """
        try:
            import cv2
            
            # Convertir a escala de grises
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Calcular varianza de Laplacian (nitidez)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            # Normalizar (valores típicos: 0-500)
            quality = min(laplacian_var / 500.0, 1.0)
            
            return float(quality)
            
        except:
            return 0.5  # Default medio si hay error
