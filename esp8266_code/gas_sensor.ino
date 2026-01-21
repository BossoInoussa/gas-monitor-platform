// ========== DASHBOARD JAVASCRIPT TEMPS RÉEL ==========

let chart = null;
let gaugeCtx = null;
let currentAngle = 0;
let targetAngle = 0;
let currentThreshold = 300;
const API_BASE = '';

// Actualisation automatique toutes les 2 secondes
let autoRefreshInterval = null;

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Dashboard initialisé');
    initChart();
    initGauge();
    loadConfig();
    refreshData();
    
    // Démarrer l'actualisation automatique
    startAutoRefresh();
});

function startAutoRefresh() {
    // Actualiser immédiatement
    refreshData();
    
    // Puis toutes les 2 secondes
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
            animation: {
                duration: 750
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 1024,
                    title: {
                        display: true,
                        text: 'Valeur Capteur MQ-2 (0-1024)'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Temps'
                    }
                }
            }
        }
    });
}

// ========== JAUGE ANIMÉE ==========
function initGauge() {
    const canvas = document.getElementById('gaugeCanvas');
    gaugeCtx = canvas.getContext('2d');
    
    // Adapter la taille du canvas
    canvas.width = 400;
    canvas.height = 300;
    
    // Lancer l'animation de la jauge
    animateGauge();
}

function animateGauge() {
    // Animation fluide de l'aiguille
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
    
    // Effacer le canvas
    gaugeCtx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Dessiner l'arc de fond
    gaugeCtx.beginPath();
    gaugeCtx.arc(centerX, centerY, radius, Math.PI, 2 * Math.PI);
    gaugeCtx.lineWidth = 20;
    gaugeCtx.strokeStyle = '#e5e7eb';
    gaugeCtx.stroke();
    
    // RÉPARTITION ÉGALE : 33.33% CHACUNE
    // Zone NORMALE : 0 - 599 (33.33% de l'arc)
    const normalAngle = Math.PI + (Math.PI * 0.3333);
    gaugeCtx.beginPath();
    gaugeCtx.arc(centerX, centerY, radius, Math.PI, normalAngle);
    gaugeCtx.lineWidth = 20;
    gaugeCtx.strokeStyle = '#10b981';
    gaugeCtx.stroke();
    
    // Zone ATTENTION : 600 - 699 (33.33% de l'arc)
    const attentionAngle = Math.PI + (Math.PI * 0.6667);
    gaugeCtx.beginPath();
    gaugeCtx.arc(centerX, centerY, radius, normalAngle, attentionAngle);
    gaugeCtx.strokeStyle = '#f59e0b';
    gaugeCtx.lineWidth = 20;
    gaugeCtx.stroke();
    
    // Zone DANGER : 700 - 1024 (33.33% de l'arc)
    gaugeCtx.beginPath();
    gaugeCtx.arc(centerX, centerY, radius, attentionAngle, 2 * Math.PI);
    gaugeCtx.strokeStyle = '#ef4444';
    gaugeCtx.lineWidth = 20;
    gaugeCtx.stroke();
    
    // Dessiner les graduations avec les vraies valeurs
    const graduations = [
        { angle: 0.0, label: '0' },
        { angle: 0.1667, label: '300' },
        { angle: 0.3333, label: '599' },  // Fin zone verte
        { angle: 0.5, label: '650' },
        { angle: 0.6667, label: '699' },  // Fin zone orange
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
        
        // Afficher les valeurs
        const labelX = centerX + (radius + 25) * Math.cos(angle);
        const labelY = centerY + (radius + 25) * Math.sin(angle);
        
        gaugeCtx.fillStyle = '#374151';
        gaugeCtx.font = 'bold 13px Arial';
        gaugeCtx.textAlign = 'center';
        gaugeCtx.fillText(grad.label, labelX, labelY);
    });
    
    // Dessiner l'aiguille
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
    
    // Centre de l'aiguille
    gaugeCtx.beginPath();
    gaugeCtx.arc(centerX, centerY, 8, 0, 2 * Math.PI);
    gaugeCtx.fillStyle = '#667eea';
    gaugeCtx.fill();
}

function updateGauge(value) {
    // Calculer l'angle en fonction des seuils EXACTS - RÉPARTITION ÉGALE 33.33%
    let ratio;
    
    if (value <= 599) {
        // Zone VERTE : 0-599 correspond à 0%-33.33% de l'arc
        ratio = (value / 599) * 0.3333;
    } else if (value <= 699) {
        // Zone ORANGE : 600-699 correspond à 33.33%-66.67% de l'arc
        ratio = 0.3333 + ((value - 600) / 99) * 0.3333;
    } else {
        // Zone ROUGE : 700-1024 correspond à 66.67%-100% de l'arc
        ratio = 0.6667 + ((value - 700) / 324) * 0.3333;
        // Limiter à 100%
        if (ratio > 1) ratio = 1;
    }
    
    targetAngle = ratio * Math.PI;
    
    // Mettre à jour la valeur affichée
    document.getElementById('gaugeNumber').textContent = Math.round(value);
    
    // Mettre à jour le statut avec les SEUILS EXACTS
    const statusEl = document.getElementById('gaugeStatus');
    
    if (value >= 700) {
        // DANGER : 700-1024
        statusEl.innerHTML = '<i class="fas fa-radiation"></i> DANGER - Concentration Critique';
        statusEl.style.background = '#fee2e2';
        statusEl.style.color = '#991b1b';
    } else if (value >= 600) {
        // ATTENTION : 600-699
        statusEl.innerHTML = '<i class="fas fa-exclamation-triangle"></i> ATTENTION - Approche du Seuil';
        statusEl.style.background = '#fef3c7';
        statusEl.style.color = '#92400e';
    } else {
        // NORMAL : 0-599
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
        } else {
            document.getElementById('currentValue').textContent = '-- ppm';
            document.getElementById('systemStatus').textContent = 'En attente...';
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
    chart.data.datasets[1].data = last30.map(() => 600);  // Seuil attention
    chart.data.datasets[2].data = last30.map(() => 700);  // Seuil danger
    
    chart.update('none');
}

// Nettoyer l'interval quand on quitte la page
window.addEventListener('beforeunload', stopAutoRefresh);