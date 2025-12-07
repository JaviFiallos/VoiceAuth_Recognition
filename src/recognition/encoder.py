"""
Módulo de extracción de embeddings faciales usando FaceNet.
Genera vectores de 512 dimensiones a partir de rostros alineados.
"""
import numpy as np
import torch
from facenet_pytorch import InceptionResnetV1
from typing import Optional, List
from PIL import Image
import cv2


class FaceEncoder:
    """
    Extractor de embeddings faciales usando FaceNet (InceptionResnetV1).
    Reemplaza el método custom 8x8 grid con Transfer Learning.
    """
    
    def __init__(self, pretrained: str = 'vggface2', device: str = None):
        """
        Inicializa FaceNet pre-entrenado.
        
        Args:
            pretrained: Modelo pre-entrenado a usar:
                - 'vggface2': Entrenado en VGGFace2 dataset (recomendado)
                - 'casia-webface': Entrenado en CASIA-WebFace dataset
            device: 'cuda' o 'cpu'. Si None, detecta automáticamente.
        """
        if device is None:
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        else:
            self.device = torch.device(device)
        
        # Cargar FaceNet pre-entrenado
        self.model = InceptionResnetV1(pretrained=pretrained).eval().to(self.device)
        
        self.encoding_size = 512  # FaceNet genera embeddings de 512 dimensiones
        
        print(f"✅ FaceEncoder inicializado con FaceNet (pretrained={pretrained}, device={self.device})")
        print(f"   Embedding dimension: {self.encoding_size}")
    
    def extract_face_embedding(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        """
        Extrae embedding facial de 512 dimensiones usando FaceNet.
        
        Args:
            face_image: Rostro alineado (160x160, RGB, float32, normalizado [0,1])
                       Debe venir de MTCNN.detect_and_align_faces()
        
        Returns:
            Vector numpy de 512 dimensiones normalizado, o None si hay error
        """
        try:
            # Validar entrada
            if face_image is None or face_image.size == 0:
                print("⚠ Imagen vacía")
                return None
            
            # Convertir a tensor PyTorch
            # face_image debe estar en formato (H, W, C) con valores [0, 1]
            if face_image.dtype != np.float32:
                face_image = face_image.astype(np.float32)
            
            # Normalizar si no está en [0, 1]
            if face_image.max() > 1.0:
                face_image = face_image / 255.0
            
            # Convertir de (H, W, C) a (C, H, W) para PyTorch
            face_tensor = torch.from_numpy(face_image).permute(2, 0, 1)
            
            # Agregar dimensión de batch: (C, H, W) -> (1, C, H, W)
            face_tensor = face_tensor.unsqueeze(0).to(self.device)
            
            # Normalizar para FaceNet (mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5])
            # Esto convierte rango [0, 1] a [-1, 1]
            face_tensor = (face_tensor - 0.5) / 0.5
            
            # Generar embedding
            with torch.no_grad():
                embedding = self.model(face_tensor)
            
            # Convertir a numpy y remover dimensión de batch
            embedding_np = embedding.cpu().numpy().squeeze()
            
            # Normalizar embedding (L2 normalization)
            norm = np.linalg.norm(embedding_np)
            if norm > 0:
                embedding_np = embedding_np / norm
            
            return embedding_np.astype(np.float32)
            
        except Exception as e:
            print(f"❌ Error extrayendo embedding facial: {e}")
            return None
    
    def extract_embeddings_batch(self, face_images: List[np.ndarray]) -> List[np.ndarray]:
        """
        Extrae embeddings de múltiples rostros en batch.
        Más eficiente que procesar uno por uno.
        
        Args:
            face_images: Lista de rostros alineados (160x160, RGB, float32)
        
        Returns:
            Lista de embeddings numpy (512 dims cada uno)
        """
        try:
            if not face_images:
                return []
            
            # Preparar batch de tensores
            face_tensors = []
            for face_image in face_images:
                if face_image.dtype != np.float32:
                    face_image = face_image.astype(np.float32)
                
                if face_image.max() > 1.0:
                    face_image = face_image / 255.0
                
                face_tensor = torch.from_numpy(face_image).permute(2, 0, 1)
                face_tensors.append(face_tensor)
            
            # Stack en un solo tensor: (N, C, H, W)
            batch_tensor = torch.stack(face_tensors).to(self.device)
            
            # Normalizar para FaceNet
            batch_tensor = (batch_tensor - 0.5) / 0.5
            
            # Generar embeddings
            with torch.no_grad():
                embeddings = self.model(batch_tensor)
            
            # Convertir a numpy
            embeddings_np = embeddings.cpu().numpy()
            
            # Normalizar cada embedding (L2)
            embeddings_normalized = []
            for embedding in embeddings_np:
                norm = np.linalg.norm(embedding)
                if norm > 0:
                    embedding = embedding / norm
                embeddings_normalized.append(embedding.astype(np.float32))
            
            return embeddings_normalized
            
        except Exception as e:
            print(f"❌ Error extrayendo embeddings en batch: {e}")
            return []
    
    def extract_encoding(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        """
        Método legacy para compatibilidad con código existente.
        Redirige a extract_face_embedding().
        
        Args:
            face_image: Imagen del rostro (puede ser BGR de OpenCV)
        
        Returns:
            Embedding de 512 dimensiones
        """
        # Si la imagen viene en formato OpenCV (BGR), convertir a RGB
        if len(face_image.shape) == 3 and face_image.shape[2] == 3:
            # Asumir que es BGR, convertir a RGB
            face_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
        
        # Redimensionar a 160x160 si es necesario
        if face_image.shape[0] != 160 or face_image.shape[1] != 160:
            face_image = cv2.resize(face_image, (160, 160))
        
        # Convertir a float32 y normalizar
        if face_image.dtype != np.float32:
            face_image = face_image.astype(np.float32)
        
        if face_image.max() > 1.0:
            face_image = face_image / 255.0
        
        return self.extract_face_embedding(face_image)
    
    def compute_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Calcula similitud coseno entre dos embeddings.
        
        Args:
            embedding1: Primer embedding (512 dims)
            embedding2: Segundo embedding (512 dims)
        
        Returns:
            Similitud coseno en rango [-1, 1]
            Valores cercanos a 1 = muy similares
            Valores cercanos a -1 = muy diferentes
        """
        # Cosine similarity
        dot_product = np.dot(embedding1, embedding2)
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        
        return float(similarity)
    
    def compute_distance(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Calcula distancia euclidiana entre dos embeddings.
        
        Args:
            embedding1: Primer embedding
            embedding2: Segundo embedding
        
        Returns:
            Distancia euclidiana (valores bajos = más similares)
        """
        return float(np.linalg.norm(embedding1 - embedding2))
