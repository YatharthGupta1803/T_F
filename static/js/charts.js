/**
 * charts.js — Chart.js visualisations
 * Bengaluru Traffic Police System
 */

let chartHourly, chartCause, chartCorridor, chartHeatmapGrid;

const CHART_DEFAULTS = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      labels: {
        color: '#8ba3cc',
        font: { family: 'Inter', size: 11 },
        boxWidth: 12,
        padding: 16,
      }
    },
    tooltip: {
      backgroundColor: 'rgba(11,21,38,0.95)',
      borderColor: 'rgba(30,144,255,0.3)',
      borderWidth: 1,
      titleColor: '#e8f0fe',
      bodyColor: '#8ba3cc',
      padding: 10,
      cornerRadius: 8,
    }
  },
  animation: { duration: 800, easing: 'easeInOutQuart' },
};

// ── Hourly Distribution Bar Chart ────────────────────────────────
function renderHourlyChart(data) {
  const ctx = document.getElementById('chart-hourly');
  if (!ctx) return;
  if (chartHourly) chartHourly.destroy();

  const hours = Array.from({ length: 24 }, (_, i) => `${i.toString().padStart(2,'0')}:00`);
  const counts = hours.map((_, i) => data[i] || 0);
  const maxVal = Math.max(...counts);

  const colors = counts.map(c => {
    const ratio = c / maxVal;
    if (ratio > 0.8) return '#ff2d55';
    if (ratio > 0.6) return '#ff8c00';
    if (ratio > 0.4) return '#ffa726';
    if (ratio > 0.2) return '#1e90ff';
    return '#4a6285';
  });

  chartHourly = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: hours,
      datasets: [{
        label: 'Incidents',
        data: counts,
        backgroundColor: colors,
        borderRadius: 4,
        borderSkipped: false,
      }]
    },
    options: {
      ...CHART_DEFAULTS,
      scales: {
        x: {
          ticks: {
            color: '#4a6285',
            font: { size: 9 },
            maxRotation: 45,
            callback: (v, i) => i % 3 === 0 ? hours[i] : '',
          },
          grid: { color: 'rgba(255,255,255,0.04)' }
        },
        y: {
          ticks: { color: '#4a6285', font: { size: 10 } },
          grid: { color: 'rgba(255,255,255,0.06)' }
        }
      },
      plugins: {
        ...CHART_DEFAULTS.plugins,
        legend: { display: false },
        tooltip: {
          ...CHART_DEFAULTS.plugins.tooltip,
          callbacks: {
            title: (items) => `Hour ${items[0].label}`,
            label: (item) => `  ${item.raw} incidents`,
          }
        }
      }
    }
  });
}

// ── Event Cause Doughnut ──────────────────────────────────────────
function renderCauseChart(data) {
  const ctx = document.getElementById('chart-cause');
  if (!ctx) return;
  if (chartCause) chartCause.destroy();

  const labels = Object.keys(data).map(k => k.replace(/_/g, ' '));
  const values = Object.values(data);
  const palette = [
    '#ff2d55','#ff8c00','#ffc200','#1e90ff','#00d4aa',
    '#8c52ff','#ff6b9d','#00e676','#ff5722','#00b0ff',
    '#e040fb','#69f0ae',
  ];

  chartCause = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: palette.slice(0, labels.length).map(c => c + 'cc'),
        borderColor: palette.slice(0, labels.length),
        borderWidth: 2,
        hoverOffset: 8,
      }]
    },
    options: {
      ...CHART_DEFAULTS,
      cutout: '68%',
      plugins: {
        ...CHART_DEFAULTS.plugins,
        legend: {
          display: true,
          position: 'right',
          labels: {
            color: '#8ba3cc',
            font: { family: 'Inter', size: 10 },
            boxWidth: 10,
            padding: 8,
          }
        },
        tooltip: {
          ...CHART_DEFAULTS.plugins.tooltip,
          callbacks: {
            label: (item) => {
              const total = item.dataset.data.reduce((a, b) => a + b, 0);
              const pct = ((item.raw / total) * 100).toFixed(1);
              return `  ${item.label}: ${item.raw} (${pct}%)`;
            }
          }
        }
      }
    }
  });
}

// ── Corridor Horizontal Bar ───────────────────────────────────────
function renderCorridorChart(data) {
  const ctx = document.getElementById('chart-corridor');
  if (!ctx) return;
  if (chartCorridor) chartCorridor.destroy();

  const labels = Object.keys(data);
  const values = Object.values(data);
  const maxVal = Math.max(...values);

  chartCorridor = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Incidents',
        data: values,
        backgroundColor: values.map(v => {
          const ratio = v / maxVal;
          if (ratio > 0.7) return 'rgba(255,45,55,0.7)';
          if (ratio > 0.4) return 'rgba(255,140,0,0.7)';
          return 'rgba(30,144,255,0.6)';
        }),
        borderRadius: 4,
        borderSkipped: false,
      }]
    },
    options: {
      ...CHART_DEFAULTS,
      indexAxis: 'y',
      scales: {
        x: {
          ticks: { color: '#4a6285', font: { size: 10 } },
          grid: { color: 'rgba(255,255,255,0.04)' }
        },
        y: {
          ticks: {
            color: '#8ba3cc',
            font: { size: 10 },
            callback: (v, i) => {
              const l = labels[i];
              return l.length > 15 ? l.slice(0, 13) + '…' : l;
            }
          },
          grid: { display: false }
        }
      },
      plugins: {
        ...CHART_DEFAULTS.plugins,
        legend: { display: false },
      }
    }
  });
}

// ── 24×7 Heatmap Grid ────────────────────────────────────────────
function renderHeatmapGrid(gridData) {
  const container = document.getElementById('heatmap-grid');
  if (!container || !gridData) return;

  const { hours, days, values } = gridData;
  const maxVal = Math.max(...values.flat());

  container.innerHTML = '';

  // Header row (day labels)
  const headerSpacer = document.createElement('div');
  headerSpacer.style.cssText = 'grid-area: span 1 / span 1;';
  container.appendChild(headerSpacer);

  days.forEach(day => {
    const th = document.createElement('div');
    th.textContent = day.slice(0, 3);
    th.style.cssText = 'font-size:9px;color:#4a6285;text-align:center;padding:2px 0;';
    container.appendChild(th);
  });

  // Data rows
  hours.forEach((h, hi) => {
    // Hour label
    const hourLabel = document.createElement('div');
    hourLabel.textContent = `${h.toString().padStart(2,'0')}`;
    hourLabel.style.cssText = 'font-size:9px;color:#4a6285;text-align:right;padding-right:4px;line-height:18px;font-family:"JetBrains Mono",monospace;';
    container.appendChild(hourLabel);

    days.forEach((day, di) => {
      const val = values[hi][di] || 0;
      const ratio = maxVal > 0 ? val / maxVal : 0;
      const cell = document.createElement('div');
      cell.className = 'heatmap-cell';
      cell.title = `${day} ${h}:00 — ${val} incidents`;
      cell.style.cssText = `
        height:18px;
        background:${interpolateHeatColor(ratio)};
        border-radius:2px;
        cursor:pointer;
      `;
      container.appendChild(cell);
    });
  });

  // Set grid template
  container.style.cssText = `
    display:grid;
    grid-template-columns:28px repeat(${days.length}, 1fr);
    gap:2px;
    font-family:'JetBrains Mono',monospace;
  `;
}

function interpolateHeatColor(ratio) {
  if (ratio < 0.01) return 'rgba(255,255,255,0.04)';
  if (ratio < 0.2)  return `rgba(30,144,255,${0.15 + ratio})`;
  if (ratio < 0.4)  return `rgba(0,212,170,${0.2 + ratio * 0.5})`;
  if (ratio < 0.6)  return `rgba(255,194,0,${0.3 + ratio * 0.4})`;
  if (ratio < 0.8)  return `rgba(255,140,0,${0.5 + ratio * 0.3})`;
  return `rgba(255,45,55,${0.6 + ratio * 0.4})`;
}

// ── Load and Render All Charts ────────────────────────────────────
async function loadAndRenderCharts() {
  try {
    const resp = await fetch('/api/timeline');
    const data = await resp.json();
    renderHourlyChart(data.hourly);
    renderCauseChart(data.event_cause_dist);
    renderCorridorChart(data.corridor_counts);
    renderHeatmapGrid(data.heatmap_grid);
  } catch(e) {
    console.error('Charts load error:', e);
  }
}
