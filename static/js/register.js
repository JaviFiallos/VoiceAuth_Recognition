// register.js - Lógica de Registro con Video Multimodal

// Variables globales
let currentStep = 1;
let video, stream;
let mediaRecorder;
let recordedChunks = [];
let recordingTimer;
let recordingSeconds = 0;
const MAX_RECORDING_TIME = 15; // 15 segundos para mejores muestras

const formData = {
    nombre: '',
    email: '',
    department: ''
};

let videoBlob = null;

// Sistema de mensajes profesional
function showMessage(title, message, type = 'success', callback = null) {
    const modal = document.getElementById('message-modal');
    const icon = document.getElementById('message-icon');
    const titleEl = document.getElementById('message-title');
    const textEl = document.getElementById('message-text');
    const btnPrimary = document.getElementById('message-btn-primary');

    // Configurar icono y estilos según tipo
    icon.className = 'message-icon ' + type;
    if (type === 'success') {
        icon.textContent = '✓';
    } else if (type === 'error') {
        icon.textContent = '✕';
    } else if (type === 'warning') {
        icon.textContent = '⚠';
    }

    titleEl.textContent = title;
    textEl.innerHTML = message;
    modal.classList.add('active');

    // Configurar callback si existe
    btnPrimary.onclick = function() {
        closeMessageModal();
        if (callback) callback();
    };
}

function closeMessageModal() {
    document.getElementById('message-modal').classList.remove('active');
}

// Navegación entre pasos
function goToStep(step) {
    // Validar paso 1
    if (step === 2 && currentStep === 1) {
        const nombre = document.getElementById('nombre').value.trim();
        if (!nombre) {
            showMessage('Campo requerido', 'Por favor ingresa tu nombre completo para continuar.', 'warning');
            return;
        }
        formData.nombre = nombre;
        formData.email = document.getElementById('email').value;
        formData.department = document.getElementById('department').value;
    }

    // Validar paso 2
    if (step === 3 && currentStep === 2) {
        if (!videoBlob) {
            showMessage(
                'Video no grabado', 
                'Debes grabar un video de 10 segundos antes de continuar.<br><br>Por favor, presiona <strong>"Iniciar Grabación"</strong> y sigue las instrucciones.', 
                'warning'
            );
            return;
        }
    }

    // Actualizar UI
    document.querySelectorAll('.step-content').forEach(el => el.classList.remove('active'));
    document.getElementById(`step-${step}`).classList.add('active');

    document.querySelectorAll('.step').forEach(el => el.classList.remove('active'));
    document.getElementById(`step-indicator-${step}`).classList.add('active');

    if (step < currentStep) {
        for (let i = step + 1; i <= currentStep; i++) {
            document.getElementById(`step-indicator-${i}`).classList.remove('completed');
        }
    }

    if (step > currentStep) {
        document.getElementById(`step-indicator-${currentStep}`).classList.add('completed');
    }

    currentStep = step;

    // Inicializar paso 2
    if (step === 2 && !video) {
        initCamera();
    }

    // Inicializar paso 3
    if (step === 3) {
        updateSummary();
    }
}

// Inicializar cámara con audio
async function initCamera() {
    video = document.getElementById('video');

    try {
        stream = await navigator.mediaDevices.getUserMedia({
            video: { 
                width: { ideal: 1280 },
                height: { ideal: 720 },
                facingMode: 'user' 
            },
            audio: {
                echoCancellation: true,
                noiseSuppression: true,
                sampleRate: 44100
            }
        });
        
        video.srcObject = stream;
        
        video.onloadedmetadata = () => {
            document.getElementById('capture-message').textContent = '✓ Cámara y micrófono listos';
            document.getElementById('start-recording-btn').disabled = false;
        };
    } catch (error) {
        console.error('Error accediendo a cámara/micrófono:', error);
        document.getElementById('capture-message').innerHTML = 
            '✕ <strong>Error:</strong> No se puede acceder a la cámara o micrófono.<br>' +
            '<small>Verifica los permisos del navegador.</small>';
        showMessage(
            'Permiso Requerido',
            'Este sistema necesita acceso a tu cámara y micrófono para grabar el video de registro.<br><br>' +
            'Por favor, permite el acceso cuando el navegador lo solicite.',
            'warning'
        );
    }
}

// Iniciar grabación
async function startRecording() {
    if (!stream) {
        showMessage('Error', 'La cámara no está inicializada. Recarga la página.', 'error');
        return;
    }

    // Configurar MediaRecorder
    const options = { mimeType: 'video/webm;codecs=vp9,opus' };
    
    // Probar diferentes codecs si vp9 no está disponible
    if (!MediaRecorder.isTypeSupported(options.mimeType)) {
        options.mimeType = 'video/webm;codecs=vp8,opus';
        if (!MediaRecorder.isTypeSupported(options.mimeType)) {
            options.mimeType = 'video/webm';
        }
    }

    try {
        mediaRecorder = new MediaRecorder(stream, options);
        recordedChunks = [];

        mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                recordedChunks.push(event.data);
            }
        };

        mediaRecorder.onstop = () => {
            videoBlob = new Blob(recordedChunks, { type: 'video/webm' });
            console.log(`✓ Video grabado: ${(videoBlob.size / 1024 / 1024).toFixed(2)} MB`);
            
            document.getElementById('capture-message').innerHTML = 
                `✓ <strong>¡Grabación completa!</strong><br>` +
                `Tamaño: ${(videoBlob.size / 1024 / 1024).toFixed(2)} MB | Duración: ${MAX_RECORDING_TIME}s`;
            
            document.getElementById('next-step-btn').disabled = false;
            document.getElementById('start-recording-btn').textContent = '🔄 Grabar de nuevo';
            document.getElementById('start-recording-btn').disabled = false;
        };

        // Iniciar grabación
        mediaRecorder.start();
        recordingSeconds = 0;
        
        // Deshabilitar botón durante grabación
        document.getElementById('start-recording-btn').disabled = true;
        document.getElementById('start-recording-btn').textContent = '⏺ Grabando...';
        
        // Contador de tiempo
        updateRecordingUI();
        recordingTimer = setInterval(() => {
            recordingSeconds++;
            updateRecordingUI();
            
            // Detener automáticamente después de MAX_RECORDING_TIME segundos
            if (recordingSeconds >= MAX_RECORDING_TIME) {
                stopRecording();
            }
        }, 1000);

        document.getElementById('capture-message').innerHTML = 
            '<strong>🎥 GRABANDO</strong><br>' +
            '<small>Mueve tu cabeza y di: "Mi nombre es ' + formData.nombre + ' y autorizo el acceso"</small>';

    } catch (error) {
        console.error('Error iniciando grabación:', error);
        showMessage('Error de Grabación', 'No se pudo iniciar la grabación: ' + error.message, 'error');
    }
}

// Detener grabación
function stopRecording() {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
        clearInterval(recordingTimer);
    }
}

// Actualizar UI de grabación
function updateRecordingUI() {
    const timer = document.getElementById('recording-timer');
    timer.textContent = `${recordingSeconds}s / ${MAX_RECORDING_TIME}s`;
    
    const progress = (recordingSeconds / MAX_RECORDING_TIME) * 100;
    document.getElementById('progress-bar').style.width = `${progress}%`;
}

// Actualizar resumen
function updateSummary() {
    document.getElementById('summary-name').textContent = formData.nombre;
    document.getElementById('summary-email').textContent = formData.email || 'No proporcionado';
    document.getElementById('summary-department').textContent = formData.department;
    
    if (videoBlob) {
        document.getElementById('summary-video').textContent = 
            `Sí (${(videoBlob.size / 1024 / 1024).toFixed(2)} MB)`;
        document.getElementById('summary-audio').textContent = 'Sí';
    }
}

// Finalizar registro
async function finishRegistration() {
    if (!videoBlob) {
        showMessage('Error', 'No hay video grabado para enviar.', 'error');
        return;
    }

    document.getElementById('loading').style.display = 'block';

    try {
        // Crear FormData para enviar video
        const formDataObj = new FormData();
        formDataObj.append('name', formData.nombre);
        formDataObj.append('email', formData.email);
        formDataObj.append('department', formData.department);
        formDataObj.append('video', videoBlob, `${formData.nombre.replace(/\\s+/g, '_')}_${Date.now()}.webm`);

        console.log(`✓ Enviando video de ${(videoBlob.size / 1024 / 1024).toFixed(2)} MB...`);
        
        const response = await fetch(registerUrls.uploadVideo, {
            method: 'POST',
            body: formDataObj
            // No establecer Content-Type, el navegador lo hace automáticamente con boundary
        });

        const data = await response.json();

        if (data.success) {
            // Determinar mensaje según si se entrenó automáticamente
            let finalMessage = `<strong>${data.message}</strong><br><br>Tu video ha sido procesado correctamente.<br><br>` +
                `<strong>Video ID:</strong> ${data.video_id}<br>`;
            
            if (data.training_triggered) {
                // Entrenamiento automático exitoso
                finalMessage += `<br><strong style="color: #4CAF50;">✅ ${data.training_message || 'Modelos entrenados automáticamente'}</strong><br><br>` +
                    `<strong>¡Ya puedes iniciar sesión!</strong> El sistema está listo.<br><br>` +
                    `<em>💡 Tip: Puedes registrarte de nuevo (2-3 veces más) para mejorar la precisión del modelo.</em>`;
            } else if (data.total_persons && data.total_persons >= 2 && data.training_message) {
                // Hubo error en entrenamiento automático
                finalMessage += `<br><strong style="color: #FF9800;">⚠️ ${data.training_message}</strong>`;
            } else if (data.total_persons === 1) {
                // Es el primer usuario
                finalMessage += `<br><br><strong>📝 Eres el primer usuario registrado.</strong><br>` +
                    `Registra al menos una persona más para poder entrenar el modelo y usar el sistema.<br><br>` +
                    `<em>💡 Tip: Puedes registrarte 2-3 veces con diferentes condiciones (iluminación, ángulo) para mejorar la precisión.</em>`;
            } else {
                // Caso por defecto
                finalMessage += `<br><br>Un administrador debe entrenar el modelo para que puedas iniciar sesión.<br><br>` +
                    `<em>💡 Tip: Registra 3 videos por persona para mejor precisión.</em>`;
            }
            
            showMessage(
                '¡Registro Exitoso!',
                finalMessage,
                'success',
                function() {
                    window.location.href = registerUrls.login;
                }
            );
        } else {
            showMessage(
                'Error en el Registro',
                data.error || 'No se pudo completar el registro. Por favor, intenta nuevamente.',
                'error'
            );
        }
    } catch (error) {
        console.error('Error enviando video:', error);
        showMessage(
            'Error de Conexión',
            `No se pudo conectar con el servidor.<br><br><strong>Detalles:</strong> ${error.message}<br><br>Verifica tu conexión e intenta nuevamente.`,
            'error'
        );
    } finally {
        document.getElementById('loading').style.display = 'none';
    }
}

// Limpiar recursos al salir
window.addEventListener('beforeunload', () => {
    if (stream) {
        stream.getTracks().forEach(track => track.stop());
    }
});
