/**
 * map.js — Leaflet map with heatmap, hotspot markers, and ripple overlay
 * Bengaluru Traffic Police System
 */

let map, heatLayer, hotspotLayer, rippleLayer;
let currentMode = 'heatmap';
let rippleCircles = [];

// ── Init Map ──────────────────────────────────────────────────────
function initMap() {
  map = L.map('map', {
    center: [12.9716, 77.5946],
    zoom: 12,
    zoomControl: true,
    attributionControl: false,
  });

  // Dark OSM tiles
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    className: 'map-tiles',
  }).addTo(map);

  // Initialise layers
  hotspotLayer = L.layerGroup().addTo(map);
  rippleLayer  = L.layerGroup().addTo(map);

  // Scale control
  L.control.scale({ position: 'bottomleft', imperial: false }).addTo(map);

  // Load initial data after map sizing is resolved
  map.whenReady(() => {
    setTimeout(() => {
      map.invalidateSize();
      loadHeatmap();
      loadHotspots();
    }, 150);
  });

  // Map click: prefill sidebar
  map.on('click', function(e) {
    const { lat, lng } = e.latlng;
    document.getElementById('input-lat').value = lat.toFixed(5);
    document.getElementById('input-lon').value = lng.toFixed(5);
    showToast('Location selected from map', 'info');
  });
}

// ── Heatmap Layer ─────────────────────────────────────────────────
async function loadHeatmap() {
  try {
    const resp = await fetch('/api/heatmap');
    const data = await resp.json();

    if (heatLayer) map.removeLayer(heatLayer);

    heatLayer = L.heatLayer(data, {
      radius: 22,
      blur: 18,
      maxZoom: 16,
      max: 1.0,
      gradient: {
        0.1: '#001aff',
        0.3: '#0066ff',
        0.5: '#00aaff',
        0.65: '#ffc200',
        0.8: '#ff6600',
        1.0: '#ff0000',
      },
    });

    if (currentMode === 'heatmap') heatLayer.addTo(map);
  } catch(e) {
    console.error('Heatmap load error:', e);
  }
}

// ── Hotspot Markers ───────────────────────────────────────────────
async function loadHotspots() {
  try {
    const resp = await fetch('/api/hotspots');
    const spots = await resp.json();

    hotspotLayer.clearLayers();

    spots.forEach(spot => {
      const radius = 6 + spot.hotspot_score * 0.4;
      const marker = L.circleMarker([spot.lat, spot.lon], {
        radius: Math.min(radius, 24),
        fillColor: spot.color,
        color: spot.color,
        weight: 2,
        opacity: 0.9,
        fillOpacity: 0.6,
        className: 'hotspot-marker',
      });

      marker.bindPopup(createHotspotPopup(spot), {
        className: 'custom-popup',
      });

      marker.on('mouseover', function() { this.openPopup(); });
      hotspotLayer.addLayer(marker);
    });
  } catch(e) {
    console.error('Hotspot load error:', e);
  }
}

function createHotspotPopup(spot) {
  return `
    <div style="min-width:200px; font-family:'Inter',sans-serif;">
      <div style="font-size:13px;font-weight:700;color:${spot.color};margin-bottom:8px;">
        ${spot.category}
      </div>
      <div style="font-size:12px;color:#8ba3cc;line-height:1.8;">
        <div>🚦 <strong style="color:#e8f0fe;">Corridor:</strong> ${spot.corridor}</div>
        <div>📊 <strong style="color:#e8f0fe;">Incidents:</strong> ${spot.count}</div>
        <div>🚧 <strong style="color:#e8f0fe;">Road Closure Rate:</strong> ${spot.road_closure_rate}%</div>
        <div>⚡ <strong style="color:#e8f0fe;">Top Cause:</strong> ${spot.top_cause.replace(/_/g,' ')}</div>
        <div>🎯 <strong style="color:#e8f0fe;">Risk Score:</strong> ${spot.hotspot_score}</div>
      </div>
    </div>
  `;
}

// ── Map Mode Toggle ───────────────────────────────────────────────
function setMapMode(mode) {
  currentMode = mode;
  document.querySelectorAll('.map-toggle').forEach(b => {
    if (b.dataset.mode === mode) {
      b.classList.add('active');
    } else {
      b.classList.remove('active');
    }
  });

  if (mode === 'heatmap') {
    if (heatLayer) heatLayer.addTo(map);
    hotspotLayer.addTo(map);
    rippleLayer.clearLayers();
    clearRippleCircles();
    const ripInfo = document.getElementById('ripple-info') || document.getElementById('ripple-info-panel-box');
    if (ripInfo) ripInfo.style.display = 'none';
  } else if (mode === 'hotspots') {
    if (heatLayer) map.removeLayer(heatLayer);
    hotspotLayer.addTo(map);
    rippleLayer.clearLayers();
    clearRippleCircles();
    const ripInfo = document.getElementById('ripple-info') || document.getElementById('ripple-info-panel-box');
    if (ripInfo) ripInfo.style.display = 'none';
  } else if (mode === 'ripple') {
    if (heatLayer) map.removeLayer(heatLayer);
  }
}

// ── Ripple Effect Visualisation ───────────────────────────────────
function visualiseRipple(prediction, rippleData, centreCoords) {
  rippleLayer.clearLayers();
  clearRippleCircles();

  if (!centreCoords) return;
  const [lat, lon] = centreCoords;

  // Source pulse
  const sourcePulse = L.circleMarker([lat, lon], {
    radius: 12,
    fillColor: getRiskColor(prediction.risk_category),
    color: getRiskColor(prediction.risk_category),
    weight: 3,
    fillOpacity: 0.8,
    opacity: 1,
  }).bindPopup(`
    <div style="font-family:'Inter',sans-serif;">
      <strong style="color:${getRiskColor(prediction.risk_category)};">SOURCE — ${prediction.corridor}</strong><br>
      <span style="color:#8ba3cc;font-size:12px;">Impact: ${prediction.impact_score} | ${prediction.risk_category}</span>
    </div>
  `).addTo(rippleLayer);

  // Expanding rings
  const maxImpact = prediction.impact_score;
  [0.4, 0.7, 1.0].forEach((frac, i) => {
    setTimeout(() => {
      L.circle([lat, lon], {
        radius: (i + 1) * 800,
        fillColor: getRiskColor(prediction.risk_category),
        color: getRiskColor(prediction.risk_category),
        weight: 1,
        fillOpacity: 0.04,
        opacity: 0.3,
        dashArray: '6 6',
      }).addTo(rippleLayer);
    }, i * 200);
  });

  // Affected corridors — draw connecting lines to corridor centroids
  const corridorCentroids = getCorridorCentroids();
  rippleData.forEach((affected, idx) => {
    const centroid = corridorCentroids[affected.corridor];
    if (!centroid) return;

    const impactRatio = affected.impact / 100;
    const color = getRiskColor(affected.risk);

    setTimeout(() => {
      // Line
      L.polyline([[lat, lon], centroid], {
        color: color,
        weight: 1.5,
        opacity: 0.5,
        dashArray: '4 6',
      }).addTo(rippleLayer);

      // Node
      L.circleMarker(centroid, {
        radius: 6 + impactRatio * 8,
        fillColor: color,
        color: color,
        weight: 2,
        fillOpacity: 0.7,
        opacity: 0.9,
      }).bindPopup(`
        <div style="font-family:'Inter',sans-serif;min-width:180px;">
          <strong style="color:${color};">${affected.corridor}</strong><br>
          <div style="font-size:12px;color:#8ba3cc;line-height:1.8;margin-top:4px;">
            <div>⚡ Impact: <strong style="color:#ffa726;">${affected.impact}</strong></div>
            <div>⏱️ Delay: <strong style="color:#e8f0fe;">+${affected.delay_min} min</strong></div>
            <div>🔄 Normalise: <strong style="color:#00d4aa;">${affected.avg_normalisation_min} min</strong></div>
            <div style="margin-top:6px;font-size:11px;color:#4a6285;">${affected.diversion}</div>
          </div>
        </div>
      `).addTo(rippleLayer);
    }, idx * 80);
  });

  // Pan map to source
  map.setView([lat, lon], 12, { animate: true, duration: 1 });
}

function clearRippleCircles() {
  rippleCircles.forEach(c => c.remove());
  rippleCircles = [];
}

function getRiskColor(risk) {
  const map = {
    'Critical': '#FE5F55',  /* Bittersweet */
    'High': '#FFA726',      /* Amber */
    'Moderate': '#1E90FF',  /* Columbia Blue / Blue */
    'Low': '#00C851',       /* Green */
  };
  return map[risk] || '#1E90FF';
}

// ── Corridor Centroids (approximate) ─────────────────────────────
function getCorridorCentroids() {
  return {
    'Tumkur Road':               [13.028, 77.524],
    'Bellary Road 1':            [13.003, 77.589],
    'Bellary Road 2':            [13.050, 77.593],
    'ORR East 1':                [12.946, 77.698],
    'ORR East 2':                [12.969, 77.700],
    'ORR West 1':                [12.945, 77.523],
    'ORR North 1':               [13.025, 77.645],
    'ORR North 2':               [13.041, 77.584],
    'CBD 1':                     [12.975, 77.600],
    'CBD 2':                     [12.980, 77.605],
    'Mysore Road':               [12.955, 77.536],
    'Bannerghata Road':          [12.916, 77.600],
    'Hosur Road':                [12.908, 77.629],
    'Magadi Road':               [12.976, 77.543],
    'Old Madras Road':           [12.976, 77.625],
    'West of Chord Road':        [12.974, 77.545],
    'IRR(Thanisandra road)':     [13.053, 77.629],
    'Non-corridor':              [12.972, 77.595],
  };
}

// ── Add Event Source Marker ───────────────────────────────────────
function addSourceMarker(lat, lon, data) {
  const icon = L.divIcon({
    html: `<div style="
      width:32px;height:32px;
      background:${getRiskColor(data.risk_category)};
      border-radius:50% 50% 50% 0;
      transform:rotate(-45deg);
      border:3px solid white;
      box-shadow:0 0 12px ${getRiskColor(data.risk_category)};
    "></div>`,
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -32],
    className: '',
  });

  const marker = L.marker([lat, lon], { icon })
    .bindPopup(`
      <div style="font-family:'Inter',sans-serif;min-width:220px;">
        <strong style="color:${getRiskColor(data.risk_category)};">${data.event_cause.replace(/_/g,' ').toUpperCase()}</strong>
        <div style="font-size:12px;color:#8ba3cc;line-height:1.8;margin-top:6px;">
          <div>🎯 Impact Score: <strong style="color:#ffa726;">${data.impact_score}</strong></div>
          <div>⚠️ Risk: <strong style="color:${getRiskColor(data.risk_category)};">${data.risk_category}</strong></div>
          <div>👮 Officers: <strong style="color:#e8f0fe;">${data.officers_required}</strong></div>
          <div>🚧 Barricades: <strong style="color:#e8f0fe;">${data.barricades_required}</strong></div>
        </div>
      </div>
    `, { className: 'custom-popup' })
    .addTo(rippleLayer);

  marker.openPopup();
  return marker;
}
