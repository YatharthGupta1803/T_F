# 🚦 TrafficIQ — Bengaluru Traffic Police Traffic Forecasting System

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-v3.0-lightgrey.svg?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Leaflet.js](https://img.shields.io/badge/Leaflet-v1.9-green.svg?style=for-the-badge&logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![Chart.js](https://img.shields.io/badge/Chart.js-v4.0-ff6384.svg?style=for-the-badge&logo=chartdotjs&logoColor=white)](https://www.chartjs.org/)

An AI-powered traffic forecasting, predictive modeling, and command centre simulation dashboard built specifically for the **Bengaluru Traffic Police**. Leveraging a historical dataset of ~8,173 traffic incident logs, TrafficIQ models real-time congestion, predicts normalization timelines, optimizes emergency resource deployment, and projects downstream ripple propagation across the city's primary road network.

---

## 🧠 Core Intelligence Engines

TrafficIQ features a modular service-oriented backend architecture that processes raw incident data and predicts multi-dimensional traffic impacts:

| Engine | Description | Key Modules |
| :--- | :--- | :--- |
| **Closure Predictor** | Predicts road closure probability based on incident severity, time of day, and location. | [closure_predictor.py](file:///Users/yatharthgupta/Desktop/Traffic_Prediction_03/services/closure_predictor.py) |
| **Impact Engine** | Estimates normalization time, expected delay multiplier, and dynamic corridor risk levels. | [impact_engine.py](file:///Users/yatharthgupta/Desktop/Traffic_Prediction_03/services/impact_engine.py) |
| **Ripple Engine** | Traces downstream ripple effects through the road network graph using a spatial BFS search. | [ripple_engine.py](file:///Users/yatharthgupta/Desktop/Traffic_Prediction_03/services/ripple_engine.py) |
| **Resource Dispatcher** | Recommends optimal number of barricades, police personnel, and tow trucks required. | [resource_engine.py](file:///Users/yatharthgupta/Desktop/Traffic_Prediction_03/services/resource_engine.py) |
| **Feedback Calibration** | Readjusts predictive confidence based on historic accuracy scores and dispatcher overrides. | [feedback_calibration_engine.py](file:///Users/yatharthgupta/Desktop/Traffic_Prediction_03/services/feedback_calibration_engine.py) |

---

## 🖥️ Custom Design System & Visual Style

The interface is built around a custom design system detailed in [DESIGN.md](file:///Users/yatharthgupta/Desktop/Traffic_Prediction_03/DESIGN.md), drawing inspiration from **High-Contrast Editorial** visuals. 

* **Brand Colors:**
  * **Bittersweet (#FE5F55)** — Primary accent for critical status signals, alerts, and focal interactive elements.
  * **Ghost White (#F7F7FF)** — Base layout canvas offering a crisp, paper-like background.
  * **Columbia Blue (#BDD5EA)** — Flat container backgrounds, cards, and structured secondary panels.
  * **Payne's Gray (#495867)** — High-contrast typography and iconography ensuring AAA legibility.
* **Typography:** Strictly styled in **Archivo Narrow** to achieve high-density, authoritative layouts reminiscent of news archives and data terminals.
* **Shapes:** Strict **Sharp edges (0px border-radius)** on all inputs, buttons, cards, and modal components to convey institutional precision and structural weight.

---

## 📁 Directory Architecture

```bash
Traffic_Prediction_03/
├── app.py                   # Main Flask API gateway & endpoint orchestrator
├── requirements.txt         # Project dependencies
├── start.sh                 # Background initialization script
├── DESIGN.md                # Design system token specifications
├── services/                # Backend analytical and prediction engines
│   ├── traffic_context.py   # Traffic dataset coordinator and spatial matrix index
│   ├── closure_predictor.py # Machine learning closure probability calculator
│   ├── ripple_engine.py     # Network spatial ripple propagation model
│   └── resource_engine.py   # Resource recommendation system
├── models/                  # ML models & serializations
│   ├── preprocessor.py      # Spatial data parser & grid index calculator
│   └── closure_model.pkl    # Serialized scikit-learn model
├── templates/               # UI components
│   └── index.html           # Main command centre shell
└── static/                  # Client-side assets
    ├── css/style.css        # Rigid editorial layout stylesheet
    └── js/                  # Interactive JavaScript modules
        ├── dashboard.js     # State manager & event dispatcher
        ├── map.js           # Leaflet mapping, heatmaps, and ripple vectors
        └── charts.js        # Incident analytics dashboards (Chart.js)
```

---

## 🚀 Installation & Local Execution

### 1. Prerequisites
Ensure you have Python 3.10+ installed.

### 2. Environment Setup
Clone the repository and install all dependencies:
```bash
# Clone the repository
git clone https://github.com/YatharthGupta1803/T_F.git
cd T_F

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Running the Server
You can launch the full Flask application with:
```bash
python app.py
```
Or start the app using the convenience script:
```bash
chmod +x start.sh
./start.sh
```
Once started, navigate to **`http://localhost:5001`** in your browser.

---

## 🔌 API Documentation

All analytical engines are exposed via RESTful JSON endpoints:

* **`POST /api/predict`** — Computes incident impact metrics including normalization time, resource demands, and closure odds.
* **`POST /api/ripple`** — Calculates BFS-based cascading delays on adjacent roads given a starting incident node.
* **`GET /api/stats`** — Exposes global statistics from `dataset1.csv` for the dashboard chart overlays.
* **`POST /api/feedback`** — Registers dispatcher corrections to calibrate predictive engines dynamically.
