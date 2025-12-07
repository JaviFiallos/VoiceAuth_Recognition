/**
 * train_model.js - Lógica del Entrenamiento Multimodal
 * 
 * Fase 6: Maneja entrenamiento de clasificadores facial y de voz
 */

// Mapeo de modalidades a mensajes
const MODALITY_INFO = {
    'face': {
        title: '👁️ Entrenando Clasificador Facial...',
        message: 'Procesando embeddings FaceNet (512 dims).<br>Tiempo estimado: 2-5 minutos.'
    },
    'voice': {
        title: '🎤 Entrenando Clasificador de Voz...',
        message: 'Procesando embeddings Resemblyzer (256 dims).<br>Tiempo estimado: 2-5 minutos.'
    },
    'both': {
        title: '🔄 Entrenamiento Multimodal...',
        message: 'Entrenando ambos clasificadores (facial + voz).<br>Tiempo estimado: 5-10 minutos.<br><strong>Por favor espera...</strong>'
    }
};

// Agregar listener a todos los formularios de entrenamiento
document.querySelectorAll('.train-form').forEach(form => {
    form.addEventListener('submit', function(e) {
        // Obtener modalidad del input hidden
        const modalityInput = this.querySelector('input[name="modality"]');
        const modality = modalityInput ? modalityInput.value : 'both';
        
        // Obtener elementos de loading
        const loading = document.getElementById('loading');
        const loadingTitle = document.getElementById('loading-title');
        const loadingMessage = document.getElementById('loading-message');
        
        // Configurar mensaje según modalidad
        const info = MODALITY_INFO[modality] || MODALITY_INFO['both'];
        loadingTitle.textContent = info.title;
        loadingMessage.innerHTML = info.message;
        
        // Deshabilitar todos los botones y mostrar loading
        document.querySelectorAll('.train-form button').forEach(btn => {
            btn.disabled = true;
            btn.style.opacity = '0.5';
        });
        
        loading.style.display = 'flex';
        
        // El formulario se enviará normalmente (no preventDefault)
        console.log(`Iniciando entrenamiento con modalidad: ${modality}`);
    });
});

// Ocultar loading al cargar la página (por si hay redirect)
window.addEventListener('load', function() {
    const loading = document.getElementById('loading');
    if (loading) {
        loading.style.display = 'none';
    }
});

// Log de estadísticas (debug)
console.log('🧠 Train Model JS cargado - Fase 6: Entrenamiento Multimodal');
console.log('Modalidades disponibles: face, voice, both');
