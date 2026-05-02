/**
 * static/js/charts.js
 * Global chart helpers and utility functions
 * Chart.js is loaded via CDN in base.html
 */

// ── Global Chart Defaults ──────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Detect theme
  const isLight = document.body.classList.contains('theme-light');

  Chart.defaults.font.family = "'Inter', sans-serif";
  Chart.defaults.color       = isLight ? '#64748b' : '#94a3b8';
  Chart.defaults.borderColor = isLight ? 'rgba(0,0,0,0.06)' : 'rgba(255,255,255,0.06)';

  Chart.defaults.plugins.legend.labels.usePointStyle = true;
  Chart.defaults.plugins.legend.labels.boxWidth      = 8;
  Chart.defaults.plugins.legend.labels.padding       = 14;
});

// ── Helper: Create Gradient ────────────────────────────────────
function createGradient(ctx, colorStart, colorEnd, vertical = true) {
  const gradient = vertical
    ? ctx.createLinearGradient(0, 0, 0, 300)
    : ctx.createLinearGradient(0, 0, 300, 0);
  gradient.addColorStop(0, colorStart);
  gradient.addColorStop(1, colorEnd);
  return gradient;
}

// ── Helper: Render Mini Sparkline ─────────────────────────────
function renderSparkline(canvasId, data, color = '#00e5ff') {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  new Chart(canvas, {
    type: 'line',
    data: {
      labels: data.map((_, i) => i),
      datasets: [{
        data,
        borderColor: color,
        borderWidth: 2,
        pointRadius: 0,
        fill: true,
        backgroundColor: `${color}18`,
        tension: 0.4,
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
      scales: { x: { display: false }, y: { display: false } },
      animation: { duration: 800 }
    }
  });
}

// ── Auto-dismiss flash messages ────────────────────────────────
const flashContainer = document.getElementById('flashContainer');
if (flashContainer) {
  setTimeout(() => {
    flashContainer.style.transition = 'opacity 0.5s';
    flashContainer.style.opacity    = '0';
    setTimeout(() => flashContainer.remove(), 500);
  }, 4500);
}
