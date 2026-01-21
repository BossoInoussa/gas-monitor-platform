// ========== DASHBOARD JAVASCRIPT TEMPS RÉEL AVEC ALERTE SONORE ==========

let chart = null;
let gaugeCtx = null;
let currentAngle = 0;
let targetAngle = 0;
let currentThreshold = 700;
const API_BASE = '';

let autoRefreshInterval = null;

// SYSTÈME D'ALERTE SONORE
let alertSound = null;
let lastAlertStatus = 'NORMAL';
let soundPlaying = false;
let soundButton = null;

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Dashboard initialisé');
    initChart();
    initGauge();
    initAlertSound();
    loadConfig();
    refreshData();
    startAutoRefresh();
});

// ========== INITIALISATION SON D'ALERTE ==========
function initAlertSound() {
    // Créer l'élément audio
    alertSound = new Audio('https://assets.mixkit.co/active_storage/sfx/2869/2869-preview.mp3');
    alertSound.loop = true;
    alertSound.volume = 1.0;
    
    console.log('🔊 Système d\'alerte sonore initialisé');
}

function playAlertSound() {
    if (!alertSound || soundPlaying) return;
    
    alertSound.play()
        .then(() => {
            soundPlaying = true;
            console.log('🔊 ALERTE SONORE DÉCLENCHÉE');
            showSoundNotification();
        })
        .catch(err => {
            console.log('⚠️ Son: interaction utilisateur requise');
        });
}

function stopAlertSound() {
    if (!alertSound || !soundPlaying) return;
    
    alertSound.pause();
    alertSound.currentTime = 0;
    soundPlaying = false;
    console.log('🔇 Alerte sonore arrêtée');
    
    // Retirer la notification
    const notification = document.querySelector('.sound-notification');
    if (notification) {
        notification.remove();
    }
}

function showSoundNotification() {
    // Éviter les doublons
    const existing = document.querySelector('.sound-notification');
    if (existing) return;
    
    const notification = document.createElement('div');
    notification.className = 'alert alert-danger sound-notification';
    notification.style.display = 'flex';
    notification.style.alignItems = 'center';
    notification.style.gap = '15px';
    notification.innerHTML = `
        <i class="fas fa-volume-up" style="font-size: 1.5em;"></i>
        <div style="flex: 1;">
            <strong>ALERTE SONORE ACTIVÉE</strong><br>
            <span style="font-size: 0.9em;">Cliquez sur le bouton pour désactiver l'alarme</span>
        </div>
        <button onclick="stopAlertSound()" style="padding: 10px 20px; background: #dc2626;">
            <i class="fas fa-volume-mute"></i> Arrêter
        </button>
    `;
    
    const container = document.getElementById('alertContainer');
    container.insertBefore(notification, container.firstChild);
}

function startAutoRefresh() {
    refreshData();
    autoRefreshInterval = setInterval(() => {
        refreshData();
    }, 2000);
    console.log('✅ Actualisation automatique activée (2s)');
}

function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
}

// ========== INITIALISATION GRAPHIQUE ==========
function initChart() {
    const ctx = document.getElementById('gasChart').getContext('2d');
    chart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Concentration de Gaz',
                data: [],
                borderColor: '#667eea',
                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                tension: 0.4,
                fill: true,
                borderWidth: 3,
                pointRadius: 4,
                pointHoverRadius: 6
            }, {
                label: 'Seuil Attention (600)',
                data: [],
                borderColor: '#f59e0b',
                borderDash: [5, 5],
                borderWidth: 2,
                pointRadius: 0,
                fill: false
            }, {
                label: 'Seuil Danger (700)',
                data: [],
                borderColor: '#ef4444',
                borderDash: [5, 5],
                borderWidth: 2,
                pointRadius: 0,
                fill: false
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 750 },
            plugins: {
                legend: { display: true, position: 'top' }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 1024,
                    title: { display: true, text: 'Valeur Capteur (0-1024)' }
                },
                x: {
                    title: { display: true, text: 'Temps' }
                }
            }
        }
    });
}

// ========== JAUGE ANIMÉE ==========
function initGauge() {
    const canvas = document.getElementById('gaugeCanvas');
    gaugeCtx = canvas.getContext('2d');
    canvas.width = 400;
    canvas.height = 300;
    animateGauge();
}

function animateGauge() {
    const diff = targetAngle - currentAngle;
    currentAngle += diff * 0.1;
    drawGauge();
    requestAnimationFrame(animateGauge);
}

function drawGauge() {
    if (!gaugeCtx) return;
    
    const canvas = gaugeCtx.canvas;
    const centerX = canvas.width / 2;
    const centerY = canvas.height - 50;
    const radius = 120;
    
    gaugeCtx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Arc de fond
    gaugeCtx.beginPath();
    gaugeCtx.arc(centerX, centerY, radius, Math.PI, 2 * Math.PI);
    gaugeCtx.lineWidth = 20;
    gaugeCtx.strokeStyle = '#e5e7eb';
    gaugeCtx.stroke();
    
    // Zone NORMALE (0-599) - 33.33% de l'arc
    const normalAngle = Math.PI + (Math.PI * 0.3333);
    gaugeCtx.beginPath();
    gaugeCtx.arc(centerX, centerY, radius, Math.PI, normalAngle);
    gaugeCtx.lineWidth = 20;
    gaugeCtx.strokeStyle = '#10b981';
    gaugeCtx.stroke();
    
    // Zone ATTENTION (600-699) - 33.33% de l'arc
    const attentionAngle = Math.PI + (Math.PI * 0.6667);
    gaugeCtx.beginPath();
    gaugeCtx.arc(centerX, centerY, radius, normalAngle, attentionAngle);
    gaugeCtx.strokeStyle = '#f59e0b';
    gaugeCtx.lineWidth = 20;
    gaugeCtx.stroke();
    
    // Zone DANGER (700-1024) - 33.33% de l'arc
    gaugeCtx.beginPath();
    gaugeCtx.arc(centerX, centerY, radius, attentionAngle, 2 * Math.PI);
    gaugeCtx.strokeStyle = '#ef4444';
    gaugeCtx.lineWidth = 20;
    gaugeCtx.stroke();
    
    // Graduations
    const graduations = [
        { angle: 0.0, label: '0' },
        { angle: 0.1667, label: '300' },
        { angle: 0.3333, label: '599' },
        { angle: 0.5, label: '650' },
        { angle: 0.6667, label: '699' },
        { angle: 0.8333, label: '862' },
        { angle: 1.0, label: '1024' }
    ];
    
    graduations.forEach(grad => {
        const angle = Math.PI + (grad.angle * Math.PI);
        const startX = centerX + (radius - 15) * Math.cos(angle);
        const startY = centerY + (radius - 15) * Math.sin(angle);
        const endX = centerX + (radius + 5) * Math.cos(angle);
        const endY = centerY + (radius + 5) * Math.sin(angle);
        
        gaugeCtx.beginPath();
        gaugeCtx.moveTo(startX, startY);
        gaugeCtx.lineTo(endX, endY);
        gaugeCtx.lineWidth = 2;
        gaugeCtx.strokeStyle = '#374151';
        gaugeCtx.stroke();
        
        const labelX = centerX + (radius + 25) * Math.cos(angle);
        const labelY = centerY + (radius + 25) * Math.sin(angle);
        
        gaugeCtx.fillStyle = '#374151';
        gaugeCtx.font = 'bold 13px Arial';
        gaugeCtx.textAlign = 'center';
        gaugeCtx.fillText(grad.label, labelX, labelY);
    });
    
    // Aiguille
    const needleAngle = Math.PI + currentAngle;
    const needleLength = radius - 20;
    const needleX = centerX + needleLength * Math.cos(needleAngle);
    const needleY = centerY + needleLength * Math.sin(needleAngle);
    
    gaugeCtx.beginPath();
    gaugeCtx.moveTo(centerX, centerY);
    gaugeCtx.lineTo(needleX, needleY);
    gaugeCtx.lineWidth = 4;
    gaugeCtx.strokeStyle = '#667eea';
    gaugeCtx.lineCap = 'round';
    gaugeCtx.stroke();
    
    gaugeCtx.beginPath();
    gaugeCtx.arc(centerX, centerY, 8, 0, 2 * Math.PI);
    gaugeCtx.fillStyle = '#667eea';
    gaugeCtx.fill();
}

function updateGauge(value) {
    let ratio;
    
    if (value <= 599) {
        ratio = (value / 599) * 0.3333;
    } else if (value <= 699) {
        ratio = 0.3333 + ((value - 600) / 99) * 0.3333;
    } else {
        ratio = 0.6667 + ((value - 700) / 324) * 0.3333;
        if (ratio > 1) ratio = 1;
    }
    
    targetAngle = ratio * Math.PI;
    
    document.getElementById('gaugeNumber').textContent = Math.round(value);
    
    const statusEl = document.getElementById('gaugeStatus');
    
    if (value >= 700) {
        statusEl.innerHTML = '<i class="fas fa-radiation"></i> DANGER - Concentration Critique';
        statusEl.style.background = '#fee2e2';
        statusEl.style.color = '#991b1b';
    } else if (value >= 600) {
        statusEl.innerHTML = '<i class="fas fa-exclamation-triangle"></i> ATTENTION - Approche du Seuil';
        statusEl.style.background = '#fef3c7';
        statusEl.style.color = '#92400e';
    } else {
        statusEl.innerHTML = '<i class="fas fa-check-circle"></i> NORMAL - Niveau Sécurisé';
        statusEl.style.background = '#d1fae5';
        statusEl.style.color = '#065f46';
    }
}

// ========== ACTUALISATION DES DONNÉES ==========
async function refreshData() {
    try {
        await Promise.all([
            loadLatestData(),
            loadAllData(),
            loadStatistics()
        ]);
    } catch (error) {
        console.error('Erreur:', error);
    }
}

async function loadLatestData() {
    try {
        const response = await fetch(`${API_BASE}/api/data/latest`);
        
        if (response.ok) {
            const data = await response.json();
            updateCurrentValue(data);
            updateGauge(data.value);
            
            // GESTION ALERTE SONORE
            if (data.status === 'DANGER' && lastAlertStatus !== 'DANGER') {
                playAlertSound();
            } else if (data.status !== 'DANGER' && lastAlertStatus === 'DANGER') {
                stopAlertSound();
            }
            
            lastAlertStatus = data.status;
        }
    } catch (error) {
        console.error('Erreur latest:', error);
    }
}

async function loadAllData() {
    try {
        const response = await fetch(`${API_BASE}/api/data/all?limit=30`);
        if (response.ok) {
            const data = await response.json();
            updateChart(data);
        }
    } catch (error) {
        console.error('Erreur all data:', error);
    }
}

async function loadStatistics() {
    try {
        const response = await fetch(`${API_BASE}/api/stats`);
        if (response.ok) {
            const stats = await response.json();
            document.getElementById('maxValue').textContent = `${stats.max.toFixed(0)}`;
            document.getElementById('avgValue').textContent = `${stats.avg.toFixed(0)}`;
            document.getElementById('totalMeasures').textContent = stats.total;
        }
    } catch (error) {
        console.error('Erreur stats:', error);
    }
}

async function loadConfig() {
    try {
        const response = await fetch(`${API_BASE}/api/config/threshold`);
        if (response.ok) {
            const data = await response.json();
            currentThreshold = data.threshold;
        }
    } catch (error) {
        console.error('Erreur config:', error);
    }
}

function updateCurrentValue(data) {
    document.getElementById('currentValue').textContent = `${data.value.toFixed(0)}`;
    
    const timestamp = new Date(data.timestamp);
    document.getElementById('lastUpdate').textContent = timestamp.toLocaleString('fr-FR');
    
    const statusBadge = document.getElementById('statusBadge');
    const systemStatus = document.getElementById('systemStatus');
    
    const value = data.value;
    
    if (value >= 700) {
        statusBadge.className = 'status-badge status-danger';
        statusBadge.innerHTML = '<i class="fas fa-radiation"></i> DANGER';
        systemStatus.innerHTML = '<i class="fas fa-radiation"></i> DANGER - Concentration Critique';
        systemStatus.style.color = '#ef4444';
    } else if (value >= 600) {
        statusBadge.className = 'status-badge status-warning';
        statusBadge.innerHTML = '<i class="fas fa-exclamation-triangle"></i> ATTENTION';
        systemStatus.innerHTML = '<i class="fas fa-exclamation-triangle"></i> Attention - Approche du Seuil';
        systemStatus.style.color = '#f59e0b';
    } else {
        statusBadge.className = 'status-badge status-safe';
        statusBadge.innerHTML = '<i class="fas fa-shield-alt"></i> SÉCURISÉ';
        systemStatus.innerHTML = '<i class="fas fa-check-circle"></i> Normal';
        systemStatus.style.color = '#10b981';
    }
}

function updateChart(data) {
    const last30 = data.slice(0, 30).reverse();
    
    chart.data.labels = last30.map(d => {
        const date = new Date(d.timestamp);
        return date.toLocaleTimeString('fr-FR');
    });
    
    chart.data.datasets[0].data = last30.map(d => d.value);
    chart.data.datasets[1].data = last30.map(() => 600);
    chart.data.datasets[2].data = last30.map(() => 700);
    
    chart.update('none');
}

window.addEventListener('beforeunload', () => {
    stopAutoRefresh();
    stopAlertSound();
});