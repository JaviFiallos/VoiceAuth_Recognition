// login.js - Lógica del Login con Video Multimodal

let video, stream;
let mediaRecorder;
let recordedChunks = [];
let recordingTimer;
let recordingSeconds = 0;
const MAX_LOGIN_TIME = 15; // 15 segundos para login (consistencia con registro)

function showMessage(message, type = 'success') {
    const container = document.getElementById('message-container');
    container.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
    setTimeout(() => {
        container.innerHTML = '';
    }, 5000);
}

function openFacialLogin() {
    const modal = document.getElementById('facial-modal');
    modal.classList.add('active');

    video = document.getElementById('video');

    navigator.mediaDevices.getUserMedia({ 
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
    })
    .then(streamObj => {
        stream = streamObj;
        video.srcObject = stream;
        video.onloadedmetadata = () => {
            document.getElementById('status-text').textContent = '✓ Cámara y micrófono listos';
            document.getElementById('start-login-btn').disabled = false;
        };
    })
    .catch(err => {
        document.getElementById('status-text').innerHTML = 
            '✕ <strong>Error:</strong> ' + err.message + '<br><small>Permite acceso a cámara y micrófono</small>';
        console.error('Error accediendo a cámara/micrófono:', err);
    });
}

function closeFacialLogin() {
    const modal = document.getElementById('facial-modal');
    modal.classList.remove('active');
    
    if (stream) {
        stream.getTracks().forEach(track => track.stop());
    }
    
    if (recordingTimer) {
        clearInterval(recordingTimer);
    }
}

async function startLoginRecording() {
    if (!stream) {
        showMessage('La cámara no está inicializada. Recarga la página.', 'error');
        return;
    }

    // Configurar MediaRecorder
    const options = { mimeType: 'video/webm;codecs=vp9,opus' };
    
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

        mediaRecorder.onstop = async () => {
            const videoBlob = new Blob(recordedChunks, { type: 'video/webm' });
            console.log(`✓ Video de login grabado: ${(videoBlob.size / 1024 / 1024).toFixed(2)} MB`);
            
            document.getElementById('status-text').innerHTML = '⏳ Procesando autenticación...';
            
            // Enviar video al servidor
            await processLoginVideo(videoBlob);
        };

        // Iniciar grabación
        mediaRecorder.start();
        recordingSeconds = 0;
        
        // Deshabilitar botón durante grabación
        document.getElementById('start-login-btn').disabled = true;
        document.getElementById('start-login-btn').textContent = '⏺ Grabando...';
        
        // Mostrar timer
        document.getElementById('login-timer').style.display = 'block';
        
        // Contador de tiempo
        updateLoginUI();
        recordingTimer = setInterval(() => {
            recordingSeconds++;
            updateLoginUI();
            
            if (recordingSeconds >= MAX_LOGIN_TIME) {
                stopLoginRecording();
            }
        }, 1000);

        document.getElementById('status-text').innerHTML = 
            '<strong>🎥 GRABANDO</strong><br><small>Di: "Quiero ingresar"</small>';

    } catch (error) {
        console.error('Error iniciando grabación:', error);
        showMessage('No se pudo iniciar la grabación: ' + error.message, 'error');
    }
}

function stopLoginRecording() {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
        clearInterval(recordingTimer);
    }
}

function updateLoginUI() {
    const timer = document.getElementById('login-timer');
    timer.textContent = `${recordingSeconds}s / ${MAX_LOGIN_TIME}s`;
}

async function processLoginVideo(videoBlob) {
    try {
        const formData = new FormData();
        formData.append('video', videoBlob, `login_${Date.now()}.webm`);

        const response = await fetch(loginUrls.uploadVideo, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.authenticated) {
            // ✅ AUTENTICACIÓN EXITOSA
            const person = data.person || 'Usuario';
            const confidence = data.confidence || 0;
            const faceConf = data.face_confidence || 0;
            const voiceConf = data.voice_confidence || 0;
            
            document.getElementById('status-text').innerHTML = 
                `✓ <strong>¡Bienvenido ${person}!</strong><br>
                <div style="margin-top: 10px; font-size: 0.9em;">
                    <strong>Confianza Fusionada:</strong> ${(confidence * 100).toFixed(1)}%<br>
                    <span style="color: #2196F3;">🎭 Rostro: ${(faceConf * 100).toFixed(1)}%</span> | 
                    <span style="color: #FF9800;">🎤 Voz: ${(voiceConf * 100).toFixed(1)}%</span>
                </div>`;
            
            // Redirigir al dashboard
            setTimeout(() => {
                window.location.href = data.redirect_url || '/dashboard/';
            }, 2000);
            
        } else {
            // ❌ AUTENTICACIÓN FALLIDA
            const reason = data.reason || 'No se pudo verificar tu identidad';
            const faceConf = data.face_confidence;
            const voiceConf = data.voice_confidence;
            
            let detailsHtml = '';
            if (faceConf !== undefined && voiceConf !== undefined) {
                detailsHtml = `
                    <div style="margin-top: 8px; font-size: 0.85em; color: #666;">
                        🎭 Rostro: ${(faceConf * 100).toFixed(1)}% | 
                        🎤 Voz: ${(voiceConf * 100).toFixed(1)}%
                    </div>`;
            }
            
            document.getElementById('status-text').innerHTML = 
                `✕ <strong>Autenticación Rechazada</strong><br>
                <small>${reason}</small>
                ${detailsHtml}`;
            
            // Habilitar botón para reintentar
            document.getElementById('start-login-btn').disabled = false;
            document.getElementById('start-login-btn').textContent = '🔄 Reintentar';
            document.getElementById('login-timer').style.display = 'none';
        }
    } catch (error) {
        console.error('Error enviando video:', error);
        document.getElementById('status-text').innerHTML = 
            '✕ <strong>Error de Conexión</strong><br><small>' + error.message + '</small>';
        
        // Habilitar botón para reintentar
        document.getElementById('start-login-btn').disabled = false;
        document.getElementById('start-login-btn').textContent = '🔄 Reintentar';
        document.getElementById('login-timer').style.display = 'none';
    }
}

// Helper para obtener CSRF token
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Limpiar recursos al salir
window.addEventListener('beforeunload', () => {
    if (stream) {
        stream.getTracks().forEach(track => track.stop());
    }
});
