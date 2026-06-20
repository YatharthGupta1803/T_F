/**
 * dashboard.js — EventWise Intelligence Platform UI Controller
 * BTP Traffic Intelligence Command Center
 */

let lastPrediction = null;
let lastRippleData = [];
let corridorList   = [];
let forecastChart   = null;

// ── Initialise ────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
  // Clock
  updateClock();
  setInterval(updateClock, 1000);

  // Map
  initMap();

  // Load corridors for dropdown
  await loadCorridors();

  // Load summary stats
  await loadSummaryStats();

  // Load corridor risk bars/list
  await loadCorridorRisks();

  // Setup Charts & data loading
  await loadAndRenderCharts();

  // Form events
  setupFormEvents();

  // Setup SPA Navigation
  setupNavigation();

  // Setup Post-Event & Learning views
  setupPostEventView();
  setupLearningView();

  // Hide loading overlay
  setTimeout(() => {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
      overlay.style.opacity = '0';
      setTimeout(() => overlay.style.display = 'none', 500);
    }
  }, 1000);

  // Initial map placement for dashboard view
  teleportMap('dashboard');

  // Map mode buttons
  document.querySelectorAll('.map-toggle').forEach(btn => {
    btn.addEventListener('click', () => setMapMode(btn.dataset.mode));
  });
});

// ── Clock ─────────────────────────────────────────────────────────
function updateClock() {
  const now = new Date();
  const ist = new Intl.DateTimeFormat('en-IN', {
    timeZone: 'Asia/Kolkata',
    hour: '2-digit', minute: '2-digit', second: '2-digit',
    hour12: false,
  }).format(now);
  const el = document.getElementById('header-clock');
  if (el) el.textContent = `IST ${ist}`;
}

// ── SPA Navigation Controller ─────────────────────────────────────
const viewTitles = {
  'dashboard': 'Command Center',
  'prediction': 'Event Simulation Engine',
  'risk-map': 'Risk Map & Spatial Analysis',
  'ripple': 'Ripple Effect Propagation',
  'resource': 'Resource Allocation Matrix',
  'post-event': 'Post-Event Evaluation',
  'learning': 'Operational Feedback Engine',
};

function setupNavigation() {
  const menuItems = document.querySelectorAll('.menu-item');
  menuItems.forEach(item => {
    item.addEventListener('click', () => {
      const viewName = item.dataset.view;
      switchView(viewName);
    });
  });
}

function switchView(viewName) {
  // Update menu item active class
  document.querySelectorAll('.menu-item').forEach(el => {
    if (el.dataset.view === viewName) {
      el.classList.add('active');
    } else {
      el.classList.remove('active');
    }
  });

  // Update visible view panel
  document.querySelectorAll('.view-panel').forEach(panel => {
    if (panel.id === `view-${viewName}`) {
      panel.classList.add('active');
    } else {
      panel.classList.remove('active');
    }
  });

  // Update topbar title
  const titleEl = document.getElementById('view-title');
  if (titleEl && viewTitles[viewName]) {
    titleEl.textContent = viewTitles[viewName];
  }

  // Teleport Map instance if needed
  teleportMap(viewName);

  // Load data for specific views
  if (viewName === 'post-event') loadPostEventHistory();
  if (viewName === 'learning') loadLearningData();
}

// Teleports Leaflet map container to the active view container
function teleportMap(viewName) {
  const mapWrapper = document.getElementById('global-map-wrapper');
  
  if (!mapWrapper) return;

  if (viewName === 'dashboard') {
    const dest = document.getElementById('map-preview-container');
    if (dest) {
      dest.appendChild(mapWrapper);
      mapWrapper.style.display = 'block';
      mapWrapper.style.height = '100%';
      mapWrapper.style.position = 'relative';
    }
  } else if (viewName === 'risk-map') {
    const dest = document.getElementById('map-workspace-anchor');
    if (dest) {
      dest.appendChild(mapWrapper);
      mapWrapper.style.display = 'block';
      mapWrapper.style.height = '100%';
      mapWrapper.style.position = 'absolute';
    }
  } else if (viewName === 'ripple') {
    const dest = document.getElementById('ripple-map-anchor');
    if (dest) {
      dest.appendChild(mapWrapper);
      mapWrapper.style.display = 'block';
      mapWrapper.style.height = '100%';
      mapWrapper.style.position = 'absolute';
    }
  } else if (viewName === 'prediction') {
    const dest = document.getElementById('prediction-map-anchor');
    if (dest) {
      dest.appendChild(mapWrapper);
      mapWrapper.style.display = 'block';
      mapWrapper.style.height = '100%';
      mapWrapper.style.position = 'absolute';
    }
  } else {
    // Hide map from DOM flow on other views
    mapWrapper.style.display = 'none';
  }

  // Invalidate map size to trigger Leaflet layout update
  if (typeof map !== 'undefined' && map) {
    setTimeout(() => {
      map.invalidateSize();
    }, 100);
  }
}

// ── Load Corridors ────────────────────────────────────────────────
async function loadCorridors() {
  try {
    const resp = await fetch('/api/corridors');
    corridorList = await resp.json();
    const sel = document.getElementById('input-corridor');
    if (!sel) return;
    
    // Clear initial
    sel.innerHTML = '<option value="">— Select Corridor —</option>';
    
    corridorList.forEach(c => {
      const opt = document.createElement('option');
      opt.value = c;
      opt.textContent = c;
      sel.appendChild(opt);
    });
    // Add Non-corridor
    const ncOpt = document.createElement('option');
    ncOpt.value = 'Non-corridor';
    ncOpt.textContent = 'Non-corridor';
    sel.appendChild(ncOpt);
  } catch(e) {
    console.error('Corridors load error:', e);
  }
}

// ── Load Summary Stats ────────────────────────────────────────────
async function loadSummaryStats() {
  try {
    const resp = await fetch('/api/stats');
    const d = await resp.json();
    
    // Populate dashboard KPIs
    animateCount('dash-total-events', d.total_incidents);
    animateCount('dash-active-hotspots', d.total_hotspots);
    
    const riskEl = document.getElementById('dash-closure-risk');
    if (riskEl) {
      riskEl.textContent = d.road_closures > 5 ? 'High' : 'Moderate';
    }
    animateCount('dash-corridors', d.total_corridors || 45);
  } catch(e) {
    console.error('Stats load error:', e);
  }
}

// ── Load Corridor Risks for selection ─────────────────────────────
async function loadCorridorRisks() {
  try {
    const resp = await fetch('/api/corridor_risks');
    const rows = await resp.json();
    
    // Populate Risk Map view list
    const container = document.getElementById('cluster-list');
    if (!container) return;
    container.innerHTML = '';

    rows.slice(0, 10).forEach((row, index) => {
      const isSevere = row.risk_score > 60;
      const statusText = isSevere ? 'Severe' : 'Moderate';
      const badgeClass = isSevere ? 'error' : 'secondary';
      const trendText = index % 3 === 0 ? 'Expanding' : index % 3 === 1 ? 'Static' : 'Clearing';
      const trendIcon = index % 3 === 0 ? 'trending_up' : index % 3 === 1 ? 'drag_handle' : 'trending_down';

      const item = document.createElement('div');
      item.className = `cluster-item hover-effect ${index === 0 ? 'active' : ''}`;
      item.innerHTML = `
        <div class="cluster-item-title-row">
          <div>
            <h4>${row.corridor}</h4>
            <p>Risk Score: ${row.risk_score}</p>
          </div>
          <span class="badge-pill ${badgeClass}">${statusText}</span>
        </div>
        <div class="cluster-item-meta">
          <div class="meta-item"><span class="material-symbols-outlined">schedule</span> +${Math.round(row.risk_score/2)}m delay</div>
          <div class="meta-item"><span class="material-symbols-outlined">${trendIcon}</span> ${trendText}</div>
        </div>
      `;

      item.addEventListener('click', () => {
        // Set active class
        document.querySelectorAll('.cluster-item').forEach(el => el.classList.remove('active'));
        item.classList.add('active');

        // Select it in the prediction form
        const corridorSelect = document.getElementById('input-corridor');
        if (corridorSelect) {
          corridorSelect.value = row.corridor;
          showToast(`Corridor selected: ${row.corridor}`, 'info');
        }
      });

      container.appendChild(item);
    });
  } catch(e) {
    console.error('Corridor risks load error:', e);
  }
}

// ── Form Setup ────────────────────────────────────────────────────
function setupFormEvents() {
  const slider = document.getElementById('hour-slider');
  const display = document.getElementById('hour-display');

  if (slider && display) {
    function updateSlider() {
      const v = parseInt(slider.value);
      display.textContent = `${v.toString().padStart(2,'0')}:00`;
      if ([7,8,9,17,18,19,20].includes(v)) {
        display.style.color = '#FE5F55';
      } else {
        display.style.color = '#495867';
      }
    }
    slider.addEventListener('input', updateSlider);
    updateSlider();
  }

  // Form submit
  const predictBtn = document.getElementById('predict-btn');
  if (predictBtn) {
    predictBtn.addEventListener('click', runSimulation);
  }
}

// ── Run Simulation (Master Endpoint) ──────────────────────────────
async function runSimulation() {
  const btn = document.getElementById('predict-btn');
  if (btn) btn.classList.add('loading');

  const payload = {
    event_cause: document.getElementById('input-cause').value,
    corridor:    document.getElementById('input-corridor').value,
    day:         document.getElementById('input-day').value,
    hour:        parseInt(document.getElementById('hour-slider').value),
    lat:         parseFloat(document.getElementById('input-lat').value) || null,
    lon:         parseFloat(document.getElementById('input-lon').value) || null,
    event_type:  document.getElementById('input-event-type')?.value || 'unplanned',
    priority:    document.querySelector('input[name="priority"]:checked')?.value || 'High',
  };

  if (!payload.event_cause) {
    showToast('Please select an event cause', 'error');
    if (btn) btn.classList.remove('loading');
    return;
  }
  if (!payload.corridor) {
    showToast('Please select a corridor', 'error');
    if (btn) btn.classList.remove('loading');
    return;
  }

  try {
    // Call master simulation endpoint
    const resp = await fetch('/api/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const result = await resp.json();
    lastPrediction = result;

    if (result.error) throw new Error(result.error);

    lastRippleData = result.ripple?.affected_corridors || [];

    // Render all result panels
    renderPredictionResults(result);
    renderExplainability(result.explanation);
    renderForecastChart(result.forecast);
    renderLiveContext(result);
    renderResourceCost(result.resources);
    renderRippleTable(lastRippleData);

    // Update map views
    setMapMode('ripple');
    const coords = (payload.lat && payload.lon)
      ? [payload.lat, payload.lon]
      : getCorridorCentroids()[payload.corridor];
    if (coords) {
      addSourceMarker(coords[0], coords[1], result);
      visualiseRipple(result, lastRippleData, coords);
    }

    showToast(`Simulation complete — ${result.risk_category} Risk (Event: ${result.event_id})`, getRiskToastType(result.risk_category));

  } catch(err) {
    console.error('Simulation error:', err);
    showToast('Simulation failed: ' + err.message, 'error');
  } finally {
    if (btn) btn.classList.remove('loading');
  }
}

// ── Render Prediction Results ─────────────────────────────────────
function renderPredictionResults(d) {
  // Hide empty state and show results cards
  const emptyState = document.getElementById('results-empty-state');
  const resultsSec = document.getElementById('results-section');
  if (emptyState) emptyState.style.display = 'none';
  if (resultsSec) resultsSec.style.display = 'flex';

  // Impact Score Value & fill bar
  const scoreVal = document.getElementById('impact-value');
  const fillBar = document.getElementById('impact-score-bar');
  if (scoreVal) scoreVal.textContent = d.impact_score;
  if (fillBar) fillBar.style.width = `${d.impact_score}%`;

  // Risk Badge & card style class
  const riskBadge = document.getElementById('risk-badge');
  const riskCard = document.getElementById('risk-card-style');
  if (riskBadge) riskBadge.textContent = d.risk_category.toUpperCase();
  if (riskCard) {
    riskCard.className = 'result-metric-card risk-level-card ' + d.risk_category.toLowerCase();
  }

  // Meta text description
  const metaText = document.getElementById('impact-meta');
  if (metaText) {
    metaText.textContent = d.risk_action || `${d.event_cause.replace(/_/g,' ')} on ${d.corridor}`;
  }

  // Road closure gauge
  const closureProb = document.getElementById('kpi-closure-prob');
  const gaugePath = document.getElementById('closure-gauge-path');
  if (closureProb) closureProb.textContent = `${d.closure_probability}%`;
  if (gaugePath) {
    gaugePath.setAttribute('stroke-dasharray', `${d.closure_probability}, 100`);
  }

  // Closure confidence
  const closureDesc = document.getElementById('closure-desc');
  const closureConf = document.getElementById('closure-confidence');
  if (closureDesc) closureDesc.textContent = d.closure_model_used ? 'ML Model (RandomForest)' : 'Historical Average';
  if (closureConf) closureConf.textContent = `Confidence: ${d.closure_confidence || d.confidence_label}`;

  // Strategic recommendations
  const officersEl = document.getElementById('kpi-officers');
  const barricadesEl = document.getElementById('kpi-barricades');
  const hotspotEl = document.getElementById('kpi-hotspot');
  const normTimeEl = document.getElementById('norm-time');
  const normRangeEl = document.getElementById('norm-range');
  const diversionEl = document.getElementById('diversion-text');

  if (officersEl) officersEl.textContent = d.officers_required;
  if (barricadesEl) barricadesEl.textContent = d.barricades_required;
  if (hotspotEl) hotspotEl.textContent = d.hotspot_category;
  if (normTimeEl) normTimeEl.textContent = d.normalisation_time_min?.estimate_fmt || '—';
  if (normRangeEl) normRangeEl.textContent = d.normalisation_time_min?.range_fmt || '—';
  if (diversionEl) diversionEl.textContent = d.diversion_recommendation;

  // Diversion & Emergency teams
  const res = d.resources || {};
  const divTeamsLi = document.getElementById('li-diversion-teams');
  const emTeamsLi = document.getElementById('li-emergency-teams');
  if (divTeamsLi && res.diversion_teams > 0) {
    divTeamsLi.style.display = 'flex';
    document.getElementById('kpi-diversion-teams').textContent = res.diversion_teams;
  }
  if (emTeamsLi && res.emergency_teams > 0) {
    emTeamsLi.style.display = 'flex';
    document.getElementById('kpi-emergency-teams').textContent = res.emergency_teams;
  }
}

// ── Render Explainability Panel ───────────────────────────────────
function renderExplainability(explanation) {
  const container = document.getElementById('explain-factors-container');
  if (!container || !explanation) return;
  container.innerHTML = '';

  const factors = Object.values(explanation);
  factors.sort((a, b) => b.weight_pct - a.weight_pct);

  factors.forEach(f => {
    const barColor = f.weight_pct > 30 ? 'var(--primary-red)' :
                     f.weight_pct > 15 ? 'var(--risk-warning)' : 'var(--risk-info)';
    const div = document.createElement('div');
    div.className = 'explain-factor';
    div.innerHTML = `
      <div class="explain-factor-header">
        <span class="explain-factor-label">${f.label}</span>
        <span class="explain-factor-pct">${f.weight_pct}%</span>
      </div>
      <div class="explain-bar-track">
        <div class="explain-bar-fill" style="width:${Math.min(f.weight_pct, 100)}%;background:${barColor}"></div>
      </div>
      <span class="explain-factor-detail">${f.detail}</span>
    `;
    container.appendChild(div);
  });
}

// ── Render Forecast Chart ─────────────────────────────────────────
function renderForecastChart(forecast) {
  if (!forecast) return;

  const peakEl = document.getElementById('forecast-peak');
  const avgEl = document.getElementById('forecast-avg');
  if (peakEl) peakEl.textContent = `${forecast.peak_hour_label} (${forecast.peak_impact})`;
  if (avgEl) avgEl.textContent = forecast.average_impact;

  const ctx = document.getElementById('chart-forecast');
  if (!ctx) return;

  if (forecastChart) forecastChart.destroy();

  const labels = forecast.timeline.map(t => t.hour_label);
  const values = forecast.timeline.map(t => t.impact_score);
  const colors = forecast.timeline.map(t => t.risk_color);

  forecastChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label: 'Impact Score',
        data: values,
        borderColor: '#FE5F55',
        backgroundColor: 'rgba(254, 95, 85, 0.08)',
        borderWidth: 3,
        fill: true,
        tension: 0.4,
        pointBackgroundColor: colors,
        pointBorderColor: colors,
        pointRadius: 5,
        pointHoverRadius: 8,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: 'rgba(73,88,103,0.95)',
          titleColor: '#fff',
          bodyColor: '#BDD5EA',
          callbacks: {
            label: (item) => `  Impact: ${item.raw}`,
          }
        }
      },
      scales: {
        x: { ticks: { color: '#6A7D93', font: { size: 11 } }, grid: { display: false } },
        y: {
          min: 0, max: 100,
          ticks: { color: '#6A7D93', font: { size: 10 } },
          grid: { color: 'rgba(189,213,234,0.3)' }
        }
      }
    }
  });
}

// ── Render Live Context Panel ─────────────────────────────────────
function renderLiveContext(result) {
  const ctx = result.live_context;
  const badge = document.getElementById('live-ctx-badge');
  const source = document.getElementById('live-ctx-source');

  if (!ctx) {
    if (badge) { badge.textContent = 'UNAVAILABLE'; badge.className = 'badge'; badge.style.color = 'var(--text-muted)'; }
    if (source) source.textContent = 'Historical Intelligence Only';
    return;
  }

  if (badge) {
    badge.textContent = ctx.live_data ? 'LIVE' : 'ESTIMATED';
    badge.className = ctx.live_data ? 'badge resolved' : 'badge warning';
  }
  if (source) source.textContent = ctx.source || '';

  const setEl = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
  setEl('live-ctx-congestion', `${ctx.congestion_index}/100`);
  setEl('live-ctx-density', ctx.traffic_density);
  setEl('live-ctx-speed', `${ctx.average_speed} km/h`);
  setEl('live-ctx-incidents', ctx.nearby_incidents);

  // Adjustment info
  const adjInfo = document.getElementById('live-adjustment-info');
  const adjText = document.getElementById('live-adjustment-text');
  if (result.adjustment_applied && adjInfo && adjText) {
    adjInfo.style.display = 'flex';
    adjText.textContent = result.adjustment_explanation;
  }
}

// ── Render Resource Cost Index ────────────────────────────────────
function renderResourceCost(resources) {
  if (!resources) return;
  const badge = document.getElementById('cost-index-badge');
  const value = document.getElementById('cost-index-value');
  if (value) value.textContent = `${resources.resource_cost_index} (${resources.resource_cost_label})`;

  if (badge) {
    const colors = { Low: '#00C851', Medium: '#FFC200', High: '#FF8C00', Critical: '#FE5F55' };
    badge.style.borderColor = colors[resources.resource_cost_label] || '#BDD5EA';
  }
}

// ── Render Ripple Affected Corridors Table ────────────────────────
function renderRippleTable(data) {
  const tbody = document.getElementById('ripple-tbody');
  const sourceEl = document.getElementById('ripple-source');
  const countEl = document.getElementById('ripple-affected-count');
  
  if (sourceEl && lastPrediction) sourceEl.textContent = lastPrediction.corridor;
  if (countEl) countEl.textContent = data.length;

  if (!tbody) return;
  tbody.innerHTML = '';

  if (!data.length) {
    tbody.innerHTML = `<tr><td colspan="4">
      <div class="empty-table-state">
        <span class="material-symbols-outlined text-[32px] text-secondary">waves</span>
        <p>No affected corridors detected for this event.</p>
      </div>
    </td></tr>`;
    return;
  }

  data.forEach(row => {
    const pct = row.impact;
    const barColor = row.risk === 'High' ? '#FE5F55' : row.risk === 'Moderate' ? '#FFA726' : '#00C851';
    const badgeClass = row.risk === 'High' ? 'error' : row.risk === 'Moderate' ? 'warning' : 'secondary';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td class="font-bold">${row.corridor}</td>
      <td>
        <div class="ripple-bar-track">
          <div class="ripple-bar-fill" style="width:${pct}%; background:${barColor};"></div>
        </div>
        <strong>${row.impact}</strong>
      </td>
      <td><span class="badge-pill ${badgeClass}">${row.risk}</span></td>
      <td class="font-bold text-alert">+${row.delay_min}m</td>
    `;
    tbody.appendChild(tr);
  });
}

// ════════════════════════════════════════════════════════════════
// POST-EVENT EVALUATION (Phase 10)
// ════════════════════════════════════════════════════════════════

function setupPostEventView() {
  const submitBtn = document.getElementById('pe-submit-btn');
  if (submitBtn) {
    submitBtn.addEventListener('click', submitPostEventEvaluation);
  }

  const eventSelect = document.getElementById('pe-event-select');
  if (eventSelect) {
    eventSelect.addEventListener('change', onPostEventSelect);
  }
}

async function loadPostEventHistory() {
  try {
    const resp = await fetch('/api/post_event/history');
    const history = await resp.json();
    const sel = document.getElementById('pe-event-select');
    if (!sel) return;
    sel.innerHTML = '<option value="">— Select Event —</option>';
    history.forEach(ev => {
      const opt = document.createElement('option');
      opt.value = ev.event_id;
      const cause = (ev.event_cause || '').replace(/_/g, ' ');
      const grade = ev.grade ? ` [Grade: ${ev.grade}]` : ev.has_outcome ? ' [Evaluated]' : '';
      opt.textContent = `${ev.event_id} — ${cause} on ${ev.corridor || '?'}${grade}`;
      sel.appendChild(opt);
    });
  } catch (e) {
    console.error('Post-event history load error:', e);
  }
}

function onPostEventSelect() {
  const sel = document.getElementById('pe-event-select');
  const id = sel?.value;
  if (!id) return;

  const summaryPanel = document.getElementById('pe-prediction-summary');
  const summaryGrid = document.getElementById('pe-summary-grid');
  // Try to load evaluation if exists
  fetch(`/api/post_event/evaluate/${id}`)
    .then(r => r.json())
    .then(data => {
      if (data.severity_detail) {
        renderPostEventReport(data);
      }
    }).catch(() => {});

  if (summaryPanel) summaryPanel.style.display = 'block';
}

async function submitPostEventEvaluation() {
  const eventId = document.getElementById('pe-event-select')?.value;
  if (!eventId) {
    showToast('Please select an event first', 'error');
    return;
  }

  const payload = {
    event_id: eventId,
    actual_severity: document.getElementById('pe-severity')?.value || 'Moderate',
    actual_duration: parseInt(document.getElementById('pe-duration')?.value || '60'),
    actual_closure: document.getElementById('pe-closure')?.value === 'true',
    officers_used: parseInt(document.getElementById('pe-officers')?.value || '5'),
    barricades_used: parseInt(document.getElementById('pe-barricades')?.value || '5'),
    notes: document.getElementById('pe-notes')?.value || '',
  };

  try {
    const resp = await fetch('/api/post_event/record', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const result = await resp.json();

    if (result.error) throw new Error(result.error);

    renderPostEventReport(result);
    showToast(`Evaluation complete — Grade: ${result.grade}`, 'success');
  } catch (e) {
    showToast('Evaluation failed: ' + e.message, 'error');
  }
}

function renderPostEventReport(data) {
  const emptyState = document.getElementById('pe-empty-state');
  const reportCard = document.getElementById('pe-report-card');
  if (emptyState) emptyState.style.display = 'none';
  if (reportCard) reportCard.style.display = 'block';

  // Grade
  const gradeCircle = document.getElementById('pe-grade-circle');
  const gradeLetter = document.getElementById('pe-grade-letter');
  const overallScore = document.getElementById('pe-overall-score');

  const gradeColors = { A: '#00C851', B: '#1E90FF', C: '#FFC200', D: '#FF8C00', F: '#FE5F55' };
  if (gradeLetter) gradeLetter.textContent = data.grade;
  if (gradeCircle) gradeCircle.style.borderColor = gradeColors[data.grade] || '#BDD5EA';
  if (gradeCircle) gradeCircle.style.color = gradeColors[data.grade] || '#BDD5EA';
  if (overallScore) overallScore.textContent = data.overall_score;

  // Accuracy metrics grid
  const accuracyGrid = document.getElementById('pe-accuracy-grid');
  if (accuracyGrid) {
    const metrics = [
      { label: 'Severity Accuracy', value: `${data.severity_accuracy}%`, detail: `${data.severity_detail?.predicted} → ${data.severity_detail?.actual}` },
      { label: 'Duration Accuracy', value: `${data.duration_accuracy}%`, detail: `${data.duration_detail?.predicted_min}min → ${data.duration_detail?.actual_min}min` },
      { label: 'Closure Accuracy', value: `${data.closure_accuracy}%`, detail: data.closure_detail?.correct ? 'Correct ✓' : 'Incorrect ✗' },
      { label: 'Resource Accuracy', value: `${data.resource_accuracy}%`, detail: `Officers: ${data.resource_detail?.officers?.predicted}→${data.resource_detail?.officers?.actual}` },
    ];
    accuracyGrid.innerHTML = metrics.map(m => `
      <div class="pe-accuracy-item">
        <span class="pe-accuracy-label">${m.label}</span>
        <span class="pe-accuracy-value">${m.value}</span>
        <span class="pe-accuracy-detail">${m.detail}</span>
      </div>
    `).join('');
  }
}

// ════════════════════════════════════════════════════════════════
// LEARNING INSIGHTS (Phase 11)
// ════════════════════════════════════════════════════════════════

function setupLearningView() {
  const recalBtn = document.getElementById('recalibrate-btn');
  if (recalBtn) {
    recalBtn.addEventListener('click', async () => {
      try {
        const resp = await fetch('/api/calibration/recalibrate', { method: 'POST' });
        const result = await resp.json();
        showToast(result.message || 'Recalibration complete', 'success');
        loadLearningData();
      } catch (e) {
        showToast('Recalibration failed: ' + e.message, 'error');
      }
    });
  }
}

async function loadLearningData() {
  try {
    // Load model info
    const modelResp = await fetch('/api/model_info');
    const modelInfo = await modelResp.json();

    const statusEl = document.getElementById('model-status');
    if (statusEl) statusEl.textContent = modelInfo.model_available ? 'Active ✓' : 'Not Loaded';

    // Feature importance
    const fiContainer = document.getElementById('feature-importance-list');
    if (fiContainer && modelInfo.feature_importances) {
      const entries = Object.entries(modelInfo.feature_importances);
      fiContainer.innerHTML = entries.map(([name, imp]) => `
        <div class="fi-row">
          <span class="fi-name">${name.replace(/_/g, ' ')}</span>
          <div class="fi-bar-track">
            <div class="fi-bar-fill" style="width:${imp * 100 * 3}%"></div>
          </div>
          <span class="fi-value">${(imp * 100).toFixed(1)}%</span>
        </div>
      `).join('');
    }

    // Calibration insights
    const insightsResp = await fetch('/api/calibration/insights');
    const insights = await insightsResp.json();

    const weightsGrid = document.getElementById('calibration-weights-grid');
    if (weightsGrid && insights.weight_summary?.length > 0) {
      weightsGrid.innerHTML = insights.weight_summary.map(w => `
        <div class="cal-weight-card">
          <span class="cal-cause">${w.event_cause.replace(/_/g, ' ')}</span>
          <span class="cal-mult">${w.multiplier.toFixed(3)}×</span>
          <span class="cal-dir">${w.direction}</span>
          <span class="cal-adj">${w.adjustment_pct > 0 ? '+' : ''}${w.adjustment_pct}%</span>
        </div>
      `).join('');
    }

    // Calibration log
    const logContainer = document.getElementById('calibration-log');
    if (logContainer && insights.recent_calibrations?.length > 0) {
      logContainer.innerHTML = insights.recent_calibrations.map(c => `
        <div class="cal-log-entry">
          <span class="cal-log-time">${new Date(c.timestamp).toLocaleString()}</span>
          <span class="cal-log-detail">${c.evaluations_processed} events → ${c.changes_made} adjustments</span>
        </div>
      `).join('');
    }

  } catch (e) {
    console.error('Learning data load error:', e);
  }
}

// ── Charts Rendering helper ───────────────────────────────────────
async function loadAndRenderCharts() {
  try {
    const resp = await fetch('/api/timeline');
    const data = await resp.json();
    
    // Draw Incident Velocity on Dashboard view
    const ctx = document.getElementById('chart-hourly-dashboard');
    if (ctx) {
      const hours = Array.from({ length: 24 }, (_, i) => `${i.toString().padStart(2,'0')}:00`);
      const counts = hours.map((_, i) => data.hourly[i] || 0);

      new Chart(ctx, {
        type: 'bar',
        data: {
          labels: hours,
          datasets: [{
            label: 'Incidents',
            data: counts,
            backgroundColor: '#BDD5EA',
            hoverBackgroundColor: '#FE5F55',
            borderRadius: 6
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { ticks: { color: '#6A7D93', font: { size: 9 } }, grid: { display: false } },
            y: { ticks: { color: '#6A7D93' }, grid: { color: '#EAF2F8' } }
          }
        }
      });
    }
  } catch(e) {
    console.error('Error loading analytics for dashboard:', e);
  }
}

// ── Utility Helpers ───────────────────────────────────────────────
function animateCount(id, target) {
  const el = document.getElementById(id);
  if (!el) return;
  const start = parseInt(el.textContent) || 0;
  const duration = 800;
  const startTime = performance.now();

  function step(now) {
    const elapsed = now - startTime;
    const progress = Math.min(elapsed / duration, 1);
    const ease = 1 - Math.pow(1 - progress, 3);
    el.textContent = Math.round(start + (target - start) * ease).toString().padStart(2, '0');
    if (progress < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

function showToast(msg, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;
  const toast = document.createElement('div');
  const icons = { success: '✅', error: '❌', info: 'ℹ️' };
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${icons[type]}</span><span>${msg}</span>`;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(120%)';
    toast.style.transition = 'all 0.3s';
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

function getRiskToastType(risk) {
  if (risk === 'Critical' || risk === 'High') return 'error';
  if (risk === 'Moderate') return 'info';
  return 'success';
}
