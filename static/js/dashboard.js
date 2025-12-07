// dashboard.js - Lógica del Dashboard

// Sistema de mensajes profesional
function showMessage(title, message, type = 'success', callback = null) {
    const modal = document.getElementById('message-modal');
    const icon = document.getElementById('message-icon');
    const titleEl = document.getElementById('message-title');
    const textEl = document.getElementById('message-text');
    const buttonsContainer = document.getElementById('message-buttons');

    icon.className = 'message-icon ' + type;
    if (type === 'success') icon.textContent = '✓';
    else if (type === 'error') icon.textContent = '✕';
    else if (type === 'warning') icon.textContent = '⚠';

    titleEl.textContent = title;
    textEl.innerHTML = message;
    
    buttonsContainer.innerHTML = '<button class="message-btn" onclick="closeMessageModal()">Aceptar</button>';
    
    modal.classList.add('active');

    if (callback) {
        buttonsContainer.querySelector('button').onclick = function() {
            closeMessageModal();
            callback();
        };
    }
}

function showConfirm(title, message, onConfirm, onCancel = null) {
    const modal = document.getElementById('message-modal');
    const icon = document.getElementById('message-icon');
    const titleEl = document.getElementById('message-title');
    const textEl = document.getElementById('message-text');
    const buttonsContainer = document.getElementById('message-buttons');

    icon.className = 'message-icon warning';
    icon.textContent = '⚠';
    titleEl.textContent = title;
    textEl.innerHTML = message;
    
    buttonsContainer.innerHTML = `
        <button class="message-btn secondary" onclick="closeMessageModal()">
            Cancelar
        </button>
        <button class="message-btn danger" id="confirm-btn">
            Confirmar
        </button>
    `;
    
    modal.classList.add('active');

    document.getElementById('confirm-btn').onclick = function() {
        closeMessageModal();
        if (onConfirm) onConfirm();
    };
}

function closeMessageModal() {
    document.getElementById('message-modal').classList.remove('active');
}

// Cargar estadísticas
async function loadStats() {
    try {
        const response = await fetch(dashboardUrls.stats);
        const data = await response.json();

        if (data.success) {
            document.getElementById('total-persons').textContent = data.total_persons;
            document.getElementById('today-recognitions').textContent = data.today_recognitions;
            document.getElementById('model-status').textContent = data.model_status;
        }
    } catch (error) {
        console.error('Error cargando estadísticas:', error);
    }
}

// Cargar lista de personas
async function loadPersons() {
    const loading = document.getElementById('loading-table');
    const table = document.getElementById('persons-table');
    const emptyState = document.getElementById('empty-state');
    const tbody = document.getElementById('persons-tbody');

    loading.style.display = 'block';
    table.style.display = 'none';
    emptyState.style.display = 'none';

    try {
        const response = await fetch(dashboardUrls.personsList);
        const data = await response.json();

        loading.style.display = 'none';

        if (data.success && data.persons.length > 0) {
            table.style.display = 'table';
            tbody.innerHTML = '';

            data.persons.forEach(person => {
                const row = document.createElement('tr');
                
                const date = new Date(person.created_at);
                const formattedDate = date.toLocaleDateString('es-ES', {
                    year: 'numeric',
                    month: 'short',
                    day: 'numeric'
                });

                row.innerHTML = `
                    <td><strong>${person.name}</strong></td>
                    <td>${person.email || '-'}</td>
                    <td>${person.department || '-'}</td>
                    <td>${person.total_encodings}</td>
                    <td>${formattedDate}</td>
                    <td>
                        <span class="badge ${person.is_active ? 'badge-success' : 'badge-danger'}">
                            ${person.is_active ? 'Activo' : 'Inactivo'}
                        </span>
                    </td>
                    <td>
                        <button class="btn btn-danger btn-sm" onclick="deletePerson('${person.id}', '${person.name}')">
                            Eliminar
                        </button>
                    </td>
                `;
                
                tbody.appendChild(row);
            });
        } else {
            emptyState.style.display = 'block';
        }
    } catch (error) {
        console.error('Error cargando personas:', error);
        loading.style.display = 'none';
        emptyState.style.display = 'block';
    }
}

// Eliminar persona
async function deletePerson(personId, personName) {
    showConfirm(
        'Confirmar Eliminación',
        `¿Estás seguro de eliminar a <strong>${personName}</strong>?<br><br>Esta acción no se puede deshacer y eliminará:<br>- Todos los encodings faciales<br>- Historial de reconocimientos<br>- Muestras visuales`,
        async function() {
            try {
                const response = await fetch(dashboardUrls.deletePerson, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken')
                    },
                    body: JSON.stringify({ person_id: personId })
                });

                const data = await response.json();

                if (data.success) {
                    showMessage(
                        'Eliminación Exitosa',
                        `<strong>${personName}</strong> ha sido eliminado correctamente del sistema.`,
                        'success',
                        function() {
                            loadPersons();
                            loadStats();
                        }
                    );
                } else {
                    showMessage(
                        'Error al Eliminar',
                        data.error || 'No se pudo eliminar la persona. Intenta nuevamente.',
                        'error'
                    );
                }
            } catch (error) {
                showMessage(
                    'Error de Conexión',
                    `No se pudo conectar con el servidor.<br><br><strong>Detalles:</strong> ${error.message}`,
                    'error'
                );
            }
        }
    );
}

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

// Inicialización
window.addEventListener('load', () => {
    loadStats();
    loadPersons();
});

// Auto-actualizar cada 30 segundos
setInterval(() => {
    loadStats();
}, 30000);
