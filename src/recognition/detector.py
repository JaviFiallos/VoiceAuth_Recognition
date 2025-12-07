"""
Módulo de detección facial usando MTCNN (Multi-task Cascaded Convolutional Networks).
Reemplaza Haar Cascades con un detector más robusto basado en deep learning.
"""
import cv2
import numpy as np
from typing import List, Tuple, Optional
from facenet_pytorch import MTCNN
import torch
from PIL import Image


class FaceDetector:
    """
    Detector de rostros usando MTCNN de facenet-pytorch.
    MTCNN detecta, alinea y prepara rostros para FaceNet.
    """
    
    def __init__(self, device: str = None):
        """
        Inicializa el detector MTCNN.
        
        Args:
            device: 'cuda' o 'cpu'. Si None, detecta automáticamente.
        """
        if device is None:
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        else:
            self.device = torch.device(device)
        
        # Configurar MTCNN
        # keep_all=True: Detectar múltiples rostros
        # post_process=False: No aplicar post-procesamiento (lo haremos manual)
        self.mtcnn = MTCNN(
            image_size=160,  # Tamaño requerido por FaceNet
            margin=0,
            min_face_size=40,
            thresholds=[0.6, 0.7, 0.7],  # Umbrales de confianza para 3 etapas
            factor=0.709,
            post_process=False,
            device=self.device,
            keep_all=True
        )
        
        print(f"✅ FaceDetector inicializado con MTCNN (device: {self.device})")
    
    def detect_faces(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detecta rostros en un frame usando MTCNN.
        
        Args:
            frame: Imagen BGR de OpenCV
        
        Returns:
            Lista de tuplas (x, y, w, h) con coordenadas de cada rostro detectado
        """
        try:
            # Convertir BGR (OpenCV) a RGB (PIL/PyTorch)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(frame_rgb)
            
            # Detectar rostros con MTCNN
            # boxes: [N, 4] con coordenadas [x1, y1, x2, y2]
            # probs: [N] con confianzas
            boxes, probs = self.mtcnn.detect(pil_image)
            
            if boxes is None:
                return []
            
            # Convertir de [x1, y1, x2, y2] a [x, y, w, h]
            faces = []
            for box in boxes:
                x1, y1, x2, y2 = box
                x = int(x1)
                y = int(y1)
                w = int(x2 - x1)
                h = int(y2 - y1)
                faces.append((x, y, w, h))
            
            return faces
            
        except Exception as e:
            print(f"❌ Error detectando rostros: {e}")
            return []
    
    def detect_and_align_faces(self, frame: np.ndarray) -> List[np.ndarray]:
        """
        Detecta y alinea rostros automáticamente.
        Esta es la función principal para usar con FaceNet.
        
        Args:
            frame: Imagen BGR de OpenCV
        
        Returns:
            Lista de imágenes de rostros alineados (160x160, RGB, float32, normalizados)
            Cada imagen está lista para ser procesada por FaceNet.
        """
        try:
            # Convertir BGR a RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(frame_rgb)
            
            # MTCNN devuelve rostros ya alineados y recortados (160x160)
            # post_process=False para obtener tensors sin normalización
            faces_tensor = self.mtcnn(pil_image)
            
            if faces_tensor is None:
                return []
            
            # Si hay un solo rostro, convertir a lista
            if faces_tensor.dim() == 3:
                faces_tensor = [faces_tensor]
            
            # Convertir tensores a arrays numpy
            faces_aligned = []
            for face_tensor in faces_tensor:
                # face_tensor es [3, 160, 160] en formato PyTorch (CHW)
                # Convertir a [160, 160, 3] formato numpy (HWC)
                face_np = face_tensor.permute(1, 2, 0).cpu().numpy()
                
                # Normalizar a rango [0, 1] si aún no está normalizado
                if face_np.max() > 1.0:
                    face_np = face_np / 255.0
                
                faces_aligned.append(face_np.astype(np.float32))
            
            return faces_aligned
            
        except Exception as e:
            print(f"❌ Error detectando y alineando rostros: {e}")
            return []
    
    def extract_face_roi(self, frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> np.ndarray:
        """
        Extrae región de interés (ROI) del rostro.
        Método legacy para compatibilidad.
        
        Args:
            frame: Imagen completa
            bbox: Tupla (x, y, w, h) con coordenadas del rostro
        
        Returns:
            Imagen del rostro recortado
        """
        x, y, w, h = bbox
        
        # Asegurar que las coordenadas están dentro de la imagen
        x = max(0, x)
        y = max(0, y)
        w = min(w, frame.shape[1] - x)
        h = min(h, frame.shape[0] - y)
        
        return frame[y:y+h, x:x+w]
    
    def draw_face_boxes(
        self,
        frame: np.ndarray,
        faces: List[Tuple[int, int, int, int]],
        color: Tuple[int, int, int] = (0, 255, 0),
        thickness: int = 2
    ) -> np.ndarray:
        """
        Dibuja rectángulos alrededor de los rostros detectados.
        
        Args:
            frame: Imagen donde dibujar
            faces: Lista de coordenadas de rostros (x, y, w, h)
            color: Color BGR del rectángulo
            thickness: Grosor de línea
        
        Returns:
            Imagen con rectángulos dibujados
        """
        frame_copy = frame.copy()
        
        for (x, y, w, h) in faces:
            cv2.rectangle(frame_copy, (x, y), (x+w, y+h), color, thickness)
        
        return frame_copy
    
    def get_largest_face(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """
        Detecta y retorna solo el rostro más grande en la imagen.
        Útil para procesamiento de login donde esperamos un solo usuario.
        
        Args:
            frame: Imagen BGR
        
        Returns:
            Rostro alineado (160x160, RGB, normalizado) o None si no hay rostros
        """
        aligned_faces = self.detect_and_align_faces(frame)
        
        if not aligned_faces:
            return None
        
        # Si hay múltiples rostros, MTCNN los ordena por tamaño/confianza
        # Retornar el primero (más grande)
        return aligned_faces[0]
