// recognition.js - Lógica de Reconocimiento en Tiempo Real

let video, canvas, ctx, overlay;
let isRunning = false;
let recognitionInterval;
let startTime;
let activeTimeInterval;

let stats = {
    facesDetected: 0,
    recognitions: 0,
    confidenceSum: 0,
    confidenceCount: 0
};

async function initCamera() {
    video = document.getElementById('video');
    canvas = document.getElementById('canvas');
    ctx = canvas.getContext('2d');
    overlay = document.getElementById('overlay');

    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            video: { width: 1280, height: 720, facingMode: 'user' }
        });
        video.srcObject = stream;
        
        video.onloadedmetadata = () => {
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            console.log('✅ Cámara inicializada');
        };
    } catch (error) {
        alert('❌ Error accediendo a la cámara: ' + error.message);
    }
}

function startRecognition() {
    if (isRunning) return;
    
    isRunning = true;
    startTime = Date.now();
    
    document.getElementById('start-btn').disabled = true;
    document.getElementById('stop-btn').disabled = false;
    document.getElementById('status-dot').classList.remove('inactive');
    document.getElementById('status-dot').classList.add('active');
    document.getElementById('status-text').textContent = 'Sistema activo - Reconociendo...';

    recognitionInterval = setInterval(processFrame, 500);
    activeTimeInterval = setInterval(updateActiveTime, 1000);
}

function stopRecognition() {
    isRunning = false;
    clearInterval(recognitionInterval);
    clearInterval(activeTimeInterval);
    
    document.getElementById('start-btn').disabled = false;
    document.getElementById('stop-btn').disabled = true;
    document.getElementById('status-dot').classList.remove('active');
    document.getElementById('status-dot').classList.add('inactive');
    document.getElementById('status-text').textContent = 'Sistema detenido';
    
    overlay.innerHTML = '';
}

async function processFrame() {
    if (!isRunning) return;

    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    const imageData = canvas.toDataURL('image/jpeg', 0.8);

    try {
        const response = await fetch(recognitionUrls.recognizeRealtime, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image: imageData })
        });

        const data = await response.json();

        if (data.success && data.faces && data.faces.length > 0) {
            drawFaces(data.faces);
            updateStats(data.faces);
            logRecognitions(data.faces);
        } else {
            overlay.innerHTML = '';
        }

    } catch (error) {
        console.error('Error:', error);
    }
}

function drawFaces(faces) {
    overlay.innerHTML = '';

    faces.forEach(face => {
        const { x, y, w, h } = face.bbox;
        const scaleX = video.offsetWidth / canvas.width;
        const scaleY = video.offsetHeight / canvas.height;

        // Box del rostro
        const box = document.createElement('div');
        box.className = 'face-box';
        box.style.left = `${x * scaleX}px`;
        box.style.top = `${y * scaleY}px`;
        box.style.width = `${w * scaleX}px`;
        box.style.height = `${h * scaleY}px`;

        if (face.status === 'confirmed') {
            box.style.borderColor = '#00ff00';  // Verde: >90%
        } else if (face.status === 'low_confidence') {
            box.style.borderColor = '#ffff00';  // Amarillo: 70-90%
        } else {
            box.style.borderColor = '#ff0000';  // Rojo: <70% o desconocido
        }

        // Label del rostro
        const label = document.createElement('div');
        label.className = 'face-label';
        label.style.left = `${x * scaleX}px`;
        label.style.top = `${(y - 30) * scaleY}px`;
        label.style.backgroundColor = box.style.borderColor;
        label.style.color = face.status === 'low_confidence' ? '#000' : '#fff';
        label.textContent = `${face.name} (${face.confidence_pct})`;

        overlay.appendChild(box);
        overlay.appendChild(label);
    });
}

function updateStats(faces) {
    stats.facesDetected += faces.length;
    
    faces.forEach(face => {
        if (face.status === 'confirmed' || face.status === 'low_confidence') {
            stats.recognitions++;
            stats.confidenceSum += face.confidence;
            stats.confidenceCount++;
        }
    });

    document.getElementById('faces-detected').textContent = stats.facesDetected;
    document.getElementById('recognitions-count').textContent = stats.recognitions;
    
    const avgConf = stats.confidenceCount > 0 ? 
        (stats.confidenceSum / stats.confidenceCount * 100).toFixed(1) : 0;
    document.getElementById('avg-confidence').textContent = avgConf + '%';
}

function logRecognitions(faces) {
    const log = document.getElementById('recognition-log');
    
    faces.forEach(face => {
        const entry = document.createElement('div');
        entry.className = 'log-entry';
        
        if (face.status === 'confirmed') {
            entry.classList.add('success');
        } else if (face.status === 'possible') {
            entry.classList.add('warning');
        } else {
            entry.classList.add('danger');
        }

        const now = new Date();
        const timeStr = now.toLocaleTimeString('es-ES');

        entry.innerHTML = `
            <div>
                <strong>${face.label}</strong><br>
                <small>Confianza: ${(face.confidence * 100).toFixed(1)}%</small>
            </div>
            <div class="log-time">${timeStr}</div>
        `;

        log.insertBefore(entry, log.firstChild);

        // Mantener solo últimas 10 entradas
        while (log.children.length > 10) {
            log.removeChild(log.lastChild);
        }
    });
}

function updateActiveTime() {
    const elapsed = Math.floor((Date.now() - startTime) / 1000);
    const minutes = Math.floor(elapsed / 60);
    const seconds = elapsed % 60;
    document.getElementById('active-time').textContent = 
        `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
}

// Inicializar cámara al cargar
window.addEventListener('load', initCamera);

// Limpiar al salir
window.addEventListener('beforeunload', () => {
    if (video && video.srcObject) {
        video.srcObject.getTracks().forEach(track => track.stop());
    }
});
