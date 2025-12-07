"""
Módulo de entrenamiento de clasificadores multimodales (rostro + voz).

Fase 6: Entrenamiento de Clasificadores
- Clasificador facial: Embeddings FaceNet (512 dims) → Clasificador
- Clasificador de voz: Embeddings Resemblyzer (256 dims) → Clasificador

Arquitectura:
- Transfer Learning: Usamos embeddings pre-entrenados como features
- Clasificadores propios: TensorFlow/Keras aprenden a identificar personas específicas
"""
import os
import time
import numpy as np
import tensorflow as tf
from pathlib import Path
from typing import Dict, Any, Tuple, List
from sklearn.preprocessing import LabelEncoder
from django.conf import settings


class ModelTrainer:
    """
    Entrenador de clasificadores multimodales.
    Soporta entrenamiento de modelos de rostro y voz por separado.
    """
    
    def __init__(self):
        """Inicializa el entrenador"""
        self.model_dir = os.path.join(settings.MEDIA_ROOT, 'models')
        Path(self.model_dir).mkdir(parents=True, exist_ok=True)
        print(f"✅ ModelTrainer inicializado. Directorio: {self.model_dir}")
    
    def load_face_encodings_from_db(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        Carga todos los encodings faciales desde PostgreSQL (Django ORM).
        
        Returns:
            Tupla (X, y) donde:
            - X: Array de shape (N, 512) con N embeddings FaceNet
            - y: Array de shape (N,) con N nombres de personas
        """
        try:
            from src.accounts.models import FaceEncoding
            
            # Obtener todos los encodings faciales con sus personas
            encodings = FaceEncoding.objects.select_related('person').filter(
                person__is_active=True
            ).order_by('person__name')
            
            if not encodings.exists():
                print("⚠️ No se encontraron face encodings en la base de datos")
                return np.array([]), np.array([])
            
            X = []
            y = []
            
            for encoding in encodings:
                try:
                    # Convertir JSON a NumPy array
                    embedding = encoding.to_numpy()
                    
                    # Validar dimensión (debe ser 512 para FaceNet)
                    if len(embedding) != 512:
                        print(f"⚠️ Embedding con dimensión incorrecta: {len(embedding)} (esperado 512)")
                        continue
                    
                    X.append(embedding)
                    y.append(encoding.person.name)
                
                except Exception as e:
                    print(f"⚠️ Error procesando encoding {encoding.id}: {e}")
                    continue
            
            if len(X) == 0:
                print("⚠️ No se pudieron cargar encodings válidos")
                return np.array([]), np.array([])
            
            X = np.array(X, dtype=np.float32)
            y = np.array(y)
            
            print(f"✅ Cargados {len(X)} face encodings de {len(set(y))} personas")
            print(f"   Dimensión de embeddings: {X.shape[1]}")
            
            return X, y
            
        except Exception as e:
            print(f"❌ Error cargando face encodings desde DB: {e}")
            import traceback
            traceback.print_exc()
            return np.array([]), np.array([])
    
    def load_voice_encodings_from_db(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        Carga todos los encodings de voz desde PostgreSQL (Django ORM).
        
        Returns:
            Tupla (X, y) donde:
            - X: Array de shape (N, 256) con N embeddings Resemblyzer
            - y: Array de shape (N,) con N nombres de personas
        """
        try:
            from src.accounts.models import VoiceEncoding
            
            # Obtener todos los encodings de voz con sus personas
            encodings = VoiceEncoding.objects.select_related('person').filter(
                person__is_active=True
            ).order_by('person__name')
            
            if not encodings.exists():
                print("⚠️ No se encontraron voice encodings en la base de datos")
                return np.array([]), np.array([])
            
            X = []
            y = []
            
            for encoding in encodings:
                try:
                    # Convertir JSON a NumPy array
                    embedding = encoding.to_numpy()
                    
                    # Validar dimensión (debe ser 256 para Resemblyzer)
                    if len(embedding) != 256:
                        print(f"⚠️ Embedding con dimensión incorrecta: {len(embedding)} (esperado 256)")
                        continue
                    
                    X.append(embedding)
                    y.append(encoding.person.name)
                
                except Exception as e:
                    print(f"⚠️ Error procesando encoding {encoding.id}: {e}")
                    continue
            
            if len(X) == 0:
                print("⚠️ No se pudieron cargar encodings válidos")
                return np.array([]), np.array([])
            
            X = np.array(X, dtype=np.float32)
            y = np.array(y)
            
            print(f"✅ Cargados {len(X)} voice encodings de {len(set(y))} personas")
            print(f"   Dimensión de embeddings: {X.shape[1]}")
            
            return X, y
            
        except Exception as e:
            print(f"❌ Error cargando voice encodings desde DB: {e}")
            import traceback
            traceback.print_exc()
            return np.array([]), np.array([])
    
    def build_face_classifier(self, num_classes: int) -> tf.keras.Model:
        """
        Construye clasificador para embeddings faciales (FaceNet 512 dims).
        
        Arquitectura:
        - Input: 512 floats (embeddings FaceNet)
        - Dense(1024, relu) + BatchNorm + Dropout(0.5)
        - Dense(512, relu) + BatchNorm + Dropout(0.3)
        - Dense(256, relu) + Dropout(0.2)
        - Output: num_classes (softmax)
        
        Args:
            num_classes: Número de clases (personas)
        
        Returns:
            Modelo compilado
        """
        model = tf.keras.models.Sequential([
            tf.keras.layers.Input(shape=(512,), name='face_embedding_input'),
            
            # Primera capa densa (reduce dimensionalidad)
            tf.keras.layers.Dense(1024, activation='relu', name='dense_1024'),
            tf.keras.layers.BatchNormalization(),
            tf.keras.layers.Dropout(0.5),
            
            # Segunda capa
            tf.keras.layers.Dense(512, activation='relu', name='dense_512'),
            tf.keras.layers.BatchNormalization(),
            tf.keras.layers.Dropout(0.3),
            
            # Tercera capa
            tf.keras.layers.Dense(256, activation='relu', name='dense_256'),
            tf.keras.layers.Dropout(0.2),
            
            # Capa de salida
            tf.keras.layers.Dense(num_classes, activation='softmax', name='output')
        ], name='FaceClassifier')
        
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
            loss='categorical_crossentropy',
            metrics=['accuracy']
        )
        
        print(f"✅ Clasificador facial construido: {num_classes} clases, input 512 dims")
        return model
    
    def build_voice_classifier(self, num_classes: int) -> tf.keras.Model:
        """
        Construye clasificador para embeddings de voz (Resemblyzer 256 dims).
        
        Arquitectura:
        - Input: 256 floats (embeddings Resemblyzer)
        - Dense(512, relu) + BatchNorm + Dropout(0.4)
        - Dense(256, relu) + BatchNorm + Dropout(0.3)
        - Dense(128, relu) + Dropout(0.2)
        - Output: num_classes (softmax)
        
        Args:
            num_classes: Número de clases (personas)
        
        Returns:
            Modelo compilado
        """
        model = tf.keras.models.Sequential([
            tf.keras.layers.Input(shape=(256,), name='voice_embedding_input'),
            
            # Primera capa (expande dimensionalidad)
            tf.keras.layers.Dense(512, activation='relu', name='dense_512'),
            tf.keras.layers.BatchNormalization(),
            tf.keras.layers.Dropout(0.4),
            
            # Segunda capa
            tf.keras.layers.Dense(256, activation='relu', name='dense_256'),
            tf.keras.layers.BatchNormalization(),
            tf.keras.layers.Dropout(0.3),
            
            # Tercera capa
            tf.keras.layers.Dense(128, activation='relu', name='dense_128'),
            tf.keras.layers.Dropout(0.2),
            
            # Capa de salida
            tf.keras.layers.Dense(num_classes, activation='softmax', name='output')
        ], name='VoiceClassifier')
        
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
            loss='categorical_crossentropy',
            metrics=['accuracy']
        )
        
        print(f"✅ Clasificador de voz construido: {num_classes} clases, input 256 dims")
        return model
    
    def train_face_classifier(self) -> Dict[str, Any]:
        """
        Entrena clasificador facial con embeddings FaceNet (512 dims).
        
        Returns:
            Diccionario con resultados del entrenamiento:
            - success: bool
            - modality: str ('face')
            - model_filename: str
            - classes_filename: str
            - accuracy: float
            - val_accuracy: float
            - training_time: float
            - total_samples: int
            - num_classes: int
            - classes: list
        """
        print("\n" + "="*60)
        print("🚀 ENTRENAMIENTO CLASIFICADOR FACIAL (FaceNet 512 dims)")
        print("="*60)
        
        # Cargar datos
        X, y = self.load_face_encodings_from_db()
        
        if len(X) == 0:
            return {
                'success': False,
                'modality': 'face',
                'error': 'No hay encodings faciales para entrenar'
            }
        
        # Codificar etiquetas
        le = LabelEncoder()
        y_int = le.fit_transform(y)
        classes = le.classes_
        num_classes = len(classes)
        
        if num_classes < 2:
            return {
                'success': False,
                'modality': 'face',
                'error': 'Se necesitan al menos 2 personas para entrenar'
            }
        
        print(f"📊 Dataset: {len(X)} muestras, {num_classes} clases")
        print(f"   Clases: {list(classes)}")
        
        # Convertir a categórico
        y_cat = tf.keras.utils.to_categorical(y_int, num_classes=num_classes)
        
        # Construir modelo
        model = self.build_face_classifier(num_classes)
        
        # Configurar hiperparámetros
        epochs = min(100, max(30, len(X) // 2))
        batch_size = max(8, min(32, len(X) // 5))
        
        print(f"⚙️ Hiperparámetros: epochs={epochs}, batch_size={batch_size}, validation_split=0.2")
        
        # Callbacks
        callbacks = [
            tf.keras.callbacks.EarlyStopping(
                monitor='val_accuracy',
                patience=15,
                restore_best_weights=True,
                verbose=1
            ),
            tf.keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss',
                patience=7,
                factor=0.5,
                min_lr=0.00001,
                verbose=1
            )
        ]
        
        # Entrenar
        start_time = time.time()
        
        history = model.fit(
            X, y_cat,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=0.2,
            verbose=1,
            callbacks=callbacks
        )
        
        training_time = time.time() - start_time
        
        print(f"⏱️ Tiempo de entrenamiento: {training_time:.2f} segundos")
        
        # Guardar modelo
        timestamp = time.strftime('%Y%m%d_%H%M%S')
        model_filename = f'face_classifier_{timestamp}.h5'
        classes_filename = f'face_classes_{timestamp}.npy'
        
        model_path = os.path.join(self.model_dir, model_filename)
        classes_path = os.path.join(self.model_dir, classes_filename)
        
        model.save(model_path)
        np.save(classes_path, classes)
        
        print(f"💾 Modelo guardado: {model_filename}")
        print(f"💾 Clases guardadas: {classes_filename}")
        
        # Preparar resultado
        final_acc = history.history['accuracy'][-1]
        val_acc = history.history.get('val_accuracy', [final_acc])[-1]
        
        print(f"✅ Clasificador facial entrenado: accuracy={final_acc:.2%}, val_accuracy={val_acc:.2%}")
        print("="*60 + "\n")
        
        return {
            'success': True,
            'modality': 'face',
            'model_filename': model_filename,
            'classes_filename': classes_filename,
            'accuracy': float(final_acc),
            'val_accuracy': float(val_acc) if val_acc is not None else None,
            'training_time': training_time,
            'total_samples': len(X),
            'num_classes': num_classes,
            'classes': list(classes)
        }
    
    def train_voice_classifier(self) -> Dict[str, Any]:
        """
        Entrena clasificador de voz con embeddings Resemblyzer (256 dims).
        
        Returns:
            Diccionario con resultados del entrenamiento:
            - success: bool
            - modality: str ('voice')
            - model_filename: str
            - classes_filename: str
            - accuracy: float
            - val_accuracy: float
            - training_time: float
            - total_samples: int
            - num_classes: int
            - classes: list
        """
        print("\n" + "="*60)
        print("🚀 ENTRENAMIENTO CLASIFICADOR DE VOZ (Resemblyzer 256 dims)")
        print("="*60)
        
        # Cargar datos
        X, y = self.load_voice_encodings_from_db()
        
        if len(X) == 0:
            return {
                'success': False,
                'modality': 'voice',
                'error': 'No hay encodings de voz para entrenar'
            }
        
        # Codificar etiquetas
        le = LabelEncoder()
        y_int = le.fit_transform(y)
        classes = le.classes_
        num_classes = len(classes)
        
        if num_classes < 2:
            return {
                'success': False,
                'modality': 'voice',
                'error': 'Se necesitan al menos 2 personas para entrenar'
            }
        
        print(f"📊 Dataset: {len(X)} muestras, {num_classes} clases")
        print(f"   Clases: {list(classes)}")
        
        # Convertir a categórico
        y_cat = tf.keras.utils.to_categorical(y_int, num_classes=num_classes)
        
        # Construir modelo
        model = self.build_voice_classifier(num_classes)
        
        # Configurar hiperparámetros
        epochs = min(100, max(30, len(X) // 2))
        batch_size = max(4, min(16, len(X) // 5))
        
        print(f"⚙️ Hiperparámetros: epochs={epochs}, batch_size={batch_size}, validation_split=0.2")
        
        # Callbacks
        callbacks = [
            tf.keras.callbacks.EarlyStopping(
                monitor='val_accuracy',
                patience=15,
                restore_best_weights=True,
                verbose=1
            ),
            tf.keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss',
                patience=7,
                factor=0.5,
                min_lr=0.00001,
                verbose=1
            )
        ]
        
        # Entrenar
        start_time = time.time()
        
        history = model.fit(
            X, y_cat,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=0.2,
            verbose=1,
            callbacks=callbacks
        )
        
        training_time = time.time() - start_time
        
        print(f"⏱️ Tiempo de entrenamiento: {training_time:.2f} segundos")
        
        # Guardar modelo
        timestamp = time.strftime('%Y%m%d_%H%M%S')
        model_filename = f'voice_classifier_{timestamp}.h5'
        classes_filename = f'voice_classes_{timestamp}.npy'
        
        model_path = os.path.join(self.model_dir, model_filename)
        classes_path = os.path.join(self.model_dir, classes_filename)
        
        model.save(model_path)
        np.save(classes_path, classes)
        
        print(f"💾 Modelo guardado: {model_filename}")
        print(f"💾 Clases guardadas: {classes_filename}")
        
        # Preparar resultado
        final_acc = history.history['accuracy'][-1]
        val_acc = history.history.get('val_accuracy', [final_acc])[-1]
        
        print(f"✅ Clasificador de voz entrenado: accuracy={final_acc:.2%}, val_accuracy={val_acc:.2%}")
        print("="*60 + "\n")
        
        return {
            'success': True,
            'modality': 'voice',
            'model_filename': model_filename,
            'classes_filename': classes_filename,
            'accuracy': float(final_acc),
            'val_accuracy': float(val_acc) if val_acc is not None else None,
            'training_time': training_time,
            'total_samples': len(X),
            'num_classes': num_classes,
            'classes': list(classes)
        }
    
    def train_both(self) -> Dict[str, Any]:
        """
        Entrena ambos clasificadores (facial y de voz).
        
        Returns:
            Diccionario con resultados combinados:
            - success: bool
            - face_result: dict
            - voice_result: dict
        """
        print("\n" + "="*70)
        print("🚀 ENTRENAMIENTO MULTIMODAL (ROSTRO + VOZ)")
        print("="*70)
        
        results = {
            'success': False,
            'face_result': None,
            'voice_result': None
        }
        
        # Entrenar clasificador facial
        face_result = self.train_face_classifier()
        results['face_result'] = face_result
        
        # Entrenar clasificador de voz
        voice_result = self.train_voice_classifier()
        results['voice_result'] = voice_result
        
        # Marcar como exitoso si al menos uno entrenó
        results['success'] = face_result.get('success', False) or voice_result.get('success', False)
        
        print("\n" + "="*70)
        print("✅ ENTRENAMIENTO MULTIMODAL COMPLETADO")
        if face_result.get('success'):
            print(f"   Facial: {face_result['accuracy']:.2%} accuracy")
        if voice_result.get('success'):
            print(f"   Voz: {voice_result['accuracy']:.2%} accuracy")
        print("="*70 + "\n")
        
        return results
