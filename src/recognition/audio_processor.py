"""
Procesador de audio para sistema de reconocimiento de voz.
Limpia audio, reduce ruido, valida calidad y extrae embeddings con Resemblyzer.
"""
import os
import numpy as np
import librosa
import soundfile as sf
import noisereduce as nr
from resemblyzer import VoiceEncoder, preprocess_wav
from typing import Dict, Optional, Tuple
from django.conf import settings


class AudioProcessor:
    """
    Procesador de audio para extracción de características de voz.
    Utiliza Resemblyzer para generar embeddings de 256 dimensiones.
    """
    
    def __init__(self):
        """Inicializa el procesador de audio y carga el modelo de voz"""
        try:
            self.voice_encoder = VoiceEncoder()
            self.sample_rate = 16000  # Resemblyzer requiere 16kHz
            
            # Crear directorio para audios procesados
            self.voice_samples_dir = os.path.join(settings.MEDIA_ROOT, 'voice_samples')
            os.makedirs(self.voice_samples_dir, exist_ok=True)
            
            print("✅ AudioProcessor inicializado con Resemblyzer")
            
        except Exception as e:
            print(f"❌ Error inicializando AudioProcessor: {e}")
            raise
    
    def clean_audio(self, audio_path: str, output_path: str = None) -> str:
        """
        Limpia audio aplicando reducción de ruido, normalización y eliminación de silencios.
        
        Args:
            audio_path: Ruta al archivo de audio original
            output_path: Ruta donde guardar audio limpio (opcional)
        
        Returns:
            Ruta al archivo de audio limpio
        
        Proceso:
            1. Cargar audio a 16kHz (requerido por Resemblyzer)
            2. Reducir ruido de fondo con noisereduce
            3. Eliminar silencios con VAD (Voice Activity Detection)
            4. Normalizar volumen
            5. Guardar audio procesado
        """
        try:
            print(f"🎵 Limpiando audio: {os.path.basename(audio_path)}")
            
            # 1. Cargar audio
            audio, sr = librosa.load(audio_path, sr=self.sample_rate)
            
            # 2. Reducir ruido de fondo
            # Estimar ruido de los primeros 0.5 segundos (asumiendo que hay silencio/ruido al inicio)
            noise_sample = audio[:int(0.5 * sr)]
            audio_denoised = nr.reduce_noise(
                y=audio,
                sr=sr,
                y_noise=noise_sample,
                stationary=True
            )
            
            print(f"   ✓ Ruido reducido")
            
            # 3. VAD: Eliminar silencios (mantener solo partes con voz)
            audio_trimmed, _ = librosa.effects.trim(
                audio_denoised,
                top_db=20,  # Umbral de silencio en dB
                frame_length=512,
                hop_length=128
            )
            
            print(f"   ✓ Silencios eliminados ({len(audio)}/{len(audio_trimmed)} samples)")
            
            # 4. Normalizar volumen (Peak normalization)
            max_amplitude = np.max(np.abs(audio_trimmed))
            if max_amplitude > 0:
                audio_normalized = audio_trimmed / max_amplitude * 0.95  # 95% del máximo
            else:
                audio_normalized = audio_trimmed
            
            print(f"   ✓ Volumen normalizado")
            
            # 5. Guardar audio limpio
            if output_path is None:
                basename = os.path.splitext(os.path.basename(audio_path))[0]
                output_path = os.path.join(self.voice_samples_dir, f"{basename}_clean.wav")
            
            sf.write(output_path, audio_normalized, sr)
            
            duration = len(audio_normalized) / sr
            print(f"✅ Audio limpio guardado: {os.path.basename(output_path)} ({duration:.2f}s)")
            
            return output_path
            
        except Exception as e:
            print(f"❌ Error limpiando audio: {e}")
            raise
    
    def extract_voice_embedding(self, audio_path: str, clean_first: bool = True) -> np.ndarray:
        """
        Extrae embedding de voz usando Resemblyzer.
        
        Args:
            audio_path: Ruta al archivo de audio
            clean_first: Si True, limpia el audio antes de extraer embedding
        
        Returns:
            Vector numpy de 256 dimensiones (embedding de voz)
        
        Raises:
            ValueError: Si el audio no cumple requisitos mínimos
        """
        try:
            # Limpiar audio si se solicita
            if clean_first:
                audio_path = self.clean_audio(audio_path)
            
            print(f"🎤 Extrayendo embedding de voz...")
            
            # Preprocesar audio con Resemblyzer
            # preprocess_wav ya maneja:
            # - Resampling a 16kHz
            # - Normalización
            # - Conversión a mono
            wav = preprocess_wav(audio_path)
            
            # Validar duración mínima (Resemblyzer requiere al menos 0.5s)
            duration = len(wav) / self.sample_rate
            if duration < 0.5:
                raise ValueError(f"Audio muy corto ({duration:.2f}s). Mínimo: 0.5s")
            
            print(f"   Duración: {duration:.2f}s")
            
            # Extraer embedding (256 dimensiones)
            embedding = self.voice_encoder.embed_utterance(wav)
            
            print(f"✅ Embedding de voz extraído: {embedding.shape}")
            
            return embedding
            
        except Exception as e:
            print(f"❌ Error extrayendo embedding de voz: {e}")
            raise
    
    def validate_audio_quality(self, audio_path: str) -> Dict[str, any]:
        """
        Valida la calidad del audio y retorna métricas.
        
        Args:
            audio_path: Ruta al archivo de audio
        
        Returns:
            Diccionario con métricas:
                - duration: Duración en segundos
                - snr: Signal-to-Noise Ratio (dB)
                - quality_score: Score de 0 a 1
                - is_valid: Booleano indicando si cumple requisitos mínimos
                - warnings: Lista de advertencias
        """
        try:
            # Cargar audio
            audio, sr = librosa.load(audio_path, sr=self.sample_rate)
            
            # Calcular duración
            duration = len(audio) / sr
            
            # Calcular SNR (Signal-to-Noise Ratio)
            snr = self._calculate_snr(audio)
            
            # Calcular RMS (Root Mean Square) energy
            rms_energy = np.sqrt(np.mean(audio**2))
            
            # Detectar si hay suficiente actividad de voz
            intervals = librosa.effects.split(audio, top_db=20)
            voice_duration = sum([(end - start) / sr for start, end in intervals])
            voice_ratio = voice_duration / duration if duration > 0 else 0
            
            # Determinar calidad
            warnings = []
            
            if duration < 1.0:
                warnings.append(f"Audio muy corto ({duration:.2f}s < 1.0s)")
            
            if duration > 20.0:
                warnings.append(f"Audio muy largo ({duration:.2f}s > 20.0s)")
            
            if snr < 10:
                warnings.append(f"SNR bajo ({snr:.1f}dB < 10dB) - mucho ruido de fondo")
            
            if rms_energy < 0.01:
                warnings.append(f"Volumen muy bajo (RMS: {rms_energy:.4f})")
            
            if voice_ratio < 0.3:
                warnings.append(f"Poca actividad de voz ({voice_ratio:.1%} del audio)")
            
            # Calcular score de calidad (0-1)
            quality_score = 0.0
            quality_score += min(duration / 5.0, 1.0) * 0.3  # 30% por duración
            quality_score += min(snr / 20.0, 1.0) * 0.3     # 30% por SNR
            quality_score += min(rms_energy / 0.1, 1.0) * 0.2  # 20% por volumen
            quality_score += voice_ratio * 0.2                 # 20% por actividad de voz
            
            is_valid = (
                1.0 <= duration <= 20.0 and
                snr >= 5 and
                rms_energy >= 0.005 and
                voice_ratio >= 0.2
            )
            
            result = {
                'duration': duration,
                'snr': snr,
                'rms_energy': rms_energy,
                'voice_ratio': voice_ratio,
                'quality_score': quality_score,
                'is_valid': is_valid,
                'warnings': warnings
            }
            
            print(f"📊 Calidad de audio:")
            print(f"   Duración: {duration:.2f}s")
            print(f"   SNR: {snr:.1f}dB")
            print(f"   Actividad de voz: {voice_ratio:.1%}")
            print(f"   Score: {quality_score:.2f}/1.00")
            print(f"   Válido: {'✅' if is_valid else '❌'}")
            
            if warnings:
                print(f"   ⚠ Advertencias:")
                for warning in warnings:
                    print(f"     - {warning}")
            
            return result
            
        except Exception as e:
            print(f"❌ Error validando audio: {e}")
            raise
    
    def _calculate_snr(self, audio: np.ndarray) -> float:
        """
        Calcula Signal-to-Noise Ratio aproximado.
        
        Args:
            audio: Array de audio
        
        Returns:
            SNR en decibeles (dB)
        """
        # Dividir audio en segmentos
        # Asumir que primeros y últimos 10% son ruido
        noise_length = int(len(audio) * 0.1)
        
        noise_sample = np.concatenate([audio[:noise_length], audio[-noise_length:]])
        signal_sample = audio[noise_length:-noise_length]
        
        # Calcular potencias
        signal_power = np.mean(signal_sample**2)
        noise_power = np.mean(noise_sample**2)
        
        # Evitar división por cero
        if noise_power == 0:
            return 100.0  # SNR muy alto
        
        # Calcular SNR en dB
        snr = 10 * np.log10(signal_power / noise_power)
        
        return max(snr, 0.0)  # Retornar mínimo 0 dB
    
    def extract_multiple_embeddings(self, audio_path: str, segment_duration: float = 2.0) -> list:
        """
        Extrae múltiples embeddings dividiendo el audio en segmentos.
        Útil para audios largos donde queremos varios embeddings.
        
        Args:
            audio_path: Ruta al audio
            segment_duration: Duración de cada segmento en segundos
        
        Returns:
            Lista de embeddings numpy
        """
        try:
            # Limpiar audio primero
            clean_path = self.clean_audio(audio_path)
            
            # Cargar audio limpio
            audio, sr = librosa.load(clean_path, sr=self.sample_rate)
            duration = len(audio) / sr
            
            # Calcular número de segmentos
            num_segments = int(duration / segment_duration)
            
            if num_segments == 0:
                # Audio muy corto, extraer un solo embedding
                return [self.extract_voice_embedding(clean_path, clean_first=False)]
            
            embeddings = []
            
            for i in range(num_segments):
                start = int(i * segment_duration * sr)
                end = int((i + 1) * segment_duration * sr)
                
                segment = audio[start:end]
                
                # Guardar segmento temporal
                temp_path = os.path.join(
                    self.voice_samples_dir,
                    f"temp_segment_{i}.wav"
                )
                sf.write(temp_path, segment, sr)
                
                # Extraer embedding del segmento
                try:
                    wav = preprocess_wav(temp_path)
                    embedding = self.voice_encoder.embed_utterance(wav)
                    embeddings.append(embedding)
                except Exception as e:
                    print(f"   ⚠ Error en segmento {i}: {e}")
                
                # Eliminar temporal
                os.remove(temp_path)
            
            print(f"✅ Extraídos {len(embeddings)} embeddings de audio")
            
            return embeddings
            
        except Exception as e:
            print(f"❌ Error extrayendo múltiples embeddings: {e}")
            raise
