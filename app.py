"""
Bengaluru Traffic Police — EventWise
AI-Powered Event Planning & Traffic Operations Copilot
Flask Backend API
"""
import os
import json
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from models.preprocessor import TrafficDataEngine

# ── Service Imports ──────────────────────────────────────────────
from services.closure_predictor import ClosurePredictor
from services.impact_engine import ImpactEngine
from services.traffic_context import TrafficContextService
from services.risk_adjustment_engine import RiskAdjustmentEngine
from services.resource_engine import ResourceEngine
from services.ripple_engine import RippleEngine
from services.forecast_engine import ForecastEngine
from services.post_event_engine import PostEventEngine
from services.feedback_calibration_engine import FeedbackCalibrationEngine

app = Flask(__name__)
CORS(app)

# ── Initialise Engines ──────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "dataset1.csv")

# Set MapMyIndia credentials from user-provided values
os.environ["MMI_ACCESS_TOKEN"] = ""
os.environ["MMI_API_KEY"] = "add5fc080e38220f8949b3cfb82728c5"
os.environ["MMI_CLIENT_ID"] = "96dHZVzsAusZ8nA7U7ip-3jjiAKmVEeWZLXL6iejrXibkArxOyTaXgTvCueHzbPOt0zbmIiqJ6QkygtTKgcBMw=="
os.environ["MMI_CLIENT_SECRET"] = "lrFxI-iSEg_QB1D4aq9QgGJTlNYDpXy8hfBF182mx7OHAoMnZGLvWV5vJ4V_dbUFckODFlluAx5VphauUzMdI4caqVaLMbp9"

print("🚦 Initialising EventWise Intelligence Platform...")

# Core data engine (preserved — original preprocessor)
engine = TrafficDataEngine(CSV_PATH)
print("✅ Traffic data engine loaded.")

# ML closure predictor
closure_predictor = ClosurePredictor()

# Feedback calibration engine (Operational Feedback Engine)
calibration_engine = FeedbackCalibrationEngine()

# Impact engine with explainability
impact_engine = ImpactEngine(engine, closure_predictor, calibration_engine)

# Traffic context service (MapMyIndia)
traffic_context = TrafficContextService()

# Risk adjustment engine (Traffic Context Fusion)
risk_adjuster = RiskAdjustmentEngine()

# Resource engine with cost scoring
resource_engine = ResourceEngine()

# Ripple engine with zone classification
ripple_engine = RippleEngine(engine)

# Forecast engine
forecast_engine = ForecastEngine(impact_engine)

# Post-event evaluation
post_event_engine = PostEventEngine()

print("✅ All intelligence services loaded successfully.")
print("═" * 50)

# ── Corridor → Police Station mapping (from historical data) ────
_corridor_station_map = {}
try:
    _grp = engine.df.groupby("corridor")["police_station"].agg(
        lambda x: x.mode().iloc[0] if len(x) > 0 else "Unknown"
    )
    _corridor_station_map = _grp.to_dict()
except Exception:
    pass


def _get_default_station(corridor: str) -> str:
    """Get most common police station for a corridor."""
    return _corridor_station_map.get(corridor, "Unknown")


# ────────────────────────────────────────────────────────────────
# Web Route
# ────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


# ────────────────────────────────────────────────────────────────
# API: Core Prediction (PRESERVED — backward compatible)
# ────────────────────────────────────────────────────────────────

@app.route("/api/predict", methods=["POST"])
def predict():
    """
    Input:  event_type, event_cause, corridor, day, hour, lat (opt), lon (opt)
    Output: impact_score, risk_category, officers, barricades, diversion, hotspot_cat
    """
    data = request.get_json(force=True)
    required = ["event_cause", "corridor", "day", "hour"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    result = engine.predict(
        event_cause=data["event_cause"],
        corridor=data["corridor"],
        day=data["day"],
        hour=int(data["hour"]),
        lat=data.get("lat"),
        lon=data.get("lon"),
    )
    return jsonify(result)


# ────────────────────────────────────────────────────────────────
# API: MASTER SIMULATION (Hero Feature — Phase 5)
# ────────────────────────────────────────────────────────────────

@app.route("/api/simulate", methods=["POST"])
def simulate():
    """
    Master simulation endpoint — chains all intelligence engines.

    Input:
        event_cause, corridor, day, hour,
        lat (opt), lon (opt), police_station (opt),
        event_type (opt), priority (opt)

    Output:
        Complete simulation result with:
        - Impact score with explainability
        - ML closure prediction with confidence
        - Live traffic context (if available)
        - Risk-adjusted scores
        - Resource recommendations with cost index
        - Ripple effect with zone classification
        - Forecast timeline
        - Diversion strategy
    """
    data = request.get_json(force=True)
    required = ["event_cause", "corridor", "day", "hour"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    event_cause = data["event_cause"]
    corridor = data["corridor"]
    day = data["day"]
    hour = int(data["hour"])
    lat = data.get("lat")
    lon = data.get("lon")
    police_station = data.get("police_station", _get_default_station(corridor))
    event_type = data.get("event_type", "unplanned")
    priority = data.get("priority", "High")

    # ── Step 1: Impact Engine (ML Closure + Explainability) ──────
    prediction = impact_engine.compute_impact(
        event_cause=event_cause,
        corridor=corridor,
        day=day,
        hour=hour,
        lat=lat,
        lon=lon,
        police_station=police_station,
        event_type=event_type,
        priority=priority,
    )

    # ── Step 2: Live Traffic Context ─────────────────────────────
    live_ctx = None
    if lat and lon:
        live_ctx = traffic_context.get_traffic_context(float(lat), float(lon))
    elif corridor != "Non-corridor":
        # Use corridor centroid
        centroids = _get_corridor_centroids()
        centroid = centroids.get(corridor)
        if centroid:
            live_ctx = traffic_context.get_traffic_context(centroid[0], centroid[1])

    # ── Step 3: Risk Adjustment (Traffic Context Fusion) ─────────
    adjusted = risk_adjuster.adjust(prediction, live_ctx)

    # ── Step 4: Ripple Effect with Zone Classification ───────────
    ripple = ripple_engine.compute_extended_ripple(
        corridor=corridor,
        impact_score=adjusted["impact_score"],
        live_context=live_ctx,
    )

    # ── Step 5: Resource Recommendations with Cost Index ─────────
    resources = resource_engine.recommend(
        impact_score=adjusted["impact_score"],
        closure_probability=adjusted["closure_probability"],
        event_cause=event_cause,
        priority=priority,
        event_type=event_type,
        live_context=live_ctx,
        ripple_count=ripple["total_affected"],
    )

    # ── Step 6: Forecast Timeline ────────────────────────────────
    forecast = forecast_engine.generate_forecast(
        event_cause=event_cause,
        corridor=corridor,
        day=day,
        start_hour=hour,
        duration_hours=8,
        police_station=police_station,
        event_type=event_type,
        priority=priority,
    )

    # ── Step 7: Diversion Strategy ───────────────────────────────
    from models.preprocessor import DIVERSION_ROUTES
    diversion = DIVERSION_ROUTES.get(
        corridor,
        "Coordinate with nearest police station for local diversion"
    )

    # ── Assemble Response ────────────────────────────────────────
    result = {
        # Core scores
        "impact_score": adjusted["impact_score"],
        "risk_category": adjusted["risk_category"],
        "risk_color": adjusted["risk_color"],
        "risk_action": adjusted.get("risk_action", ""),

        # Closure prediction
        "closure_probability": adjusted["closure_probability"],
        "closure_confidence": adjusted.get("closure_confidence", "Medium"),
        "closure_model_used": adjusted.get("closure_model_used", False),

        # Confidence
        "confidence_score": adjusted.get("confidence_score", 0.5),
        "confidence_label": adjusted.get("confidence_label", "Medium"),

        # Explainability
        "explanation": adjusted.get("explanation", {}),

        # Normalisation time
        "normalisation_time_min": adjusted.get("normalisation_time_min", {}),

        # Hotspot
        "hotspot_category": adjusted.get("hotspot_category", "Unclassified"),

        # Resources with cost index
        "resources": resources,
        "officers_required": resources["officers"],
        "barricades_required": resources["barricades"],

        # Diversion
        "diversion_recommendation": diversion,

        # Ripple effect
        "ripple": ripple,

        # Forecast
        "forecast": forecast,

        # Live traffic context
        "live_context": adjusted.get("live_context"),
        "live_context_available": adjusted.get("live_context_available", False),
        "adjustment_applied": adjusted.get("adjustment_applied", False),
        "adjustment_explanation": adjusted.get("adjustment_explanation", ""),
        "adjustment_breakdown": adjusted.get("adjustment_breakdown"),

        # Original (pre-adjustment) scores
        "original_impact_score": adjusted.get("original_impact_score"),
        "original_closure_probability": adjusted.get("original_closure_probability"),

        # Calibration
        "calibration_applied": adjusted.get("calibration_applied", False),

        # Event metadata
        "event_cause": event_cause,
        "corridor": corridor,
        "day": day,
        "hour": hour,
        "priority": priority,
        "event_type": event_type,
        "police_station": police_station,
        "road_closure_probability": adjusted["closure_probability"],
    }

    # Store prediction for post-event evaluation
    event_id = post_event_engine.store_prediction(result)
    result["event_id"] = event_id

    return jsonify(result)


# ────────────────────────────────────────────────────────────────
# API: Forecast Timeline (Phase 6)
# ────────────────────────────────────────────────────────────────

@app.route("/api/forecast", methods=["POST"])
def forecast():
    data = request.get_json(force=True)
    result = forecast_engine.generate_forecast(
        event_cause=data.get("event_cause", "vehicle_breakdown"),
        corridor=data.get("corridor", "Non-corridor"),
        day=data.get("day", "Monday"),
        start_hour=int(data.get("hour", 9)),
        duration_hours=int(data.get("duration_hours", 8)),
        police_station=data.get("police_station", "Unknown"),
        event_type=data.get("event_type", "unplanned"),
        priority=data.get("priority", "High"),
    )
    return jsonify(result)


# ────────────────────────────────────────────────────────────────
# API: Ripple Effect (PRESERVED + Extended)
# ────────────────────────────────────────────────────────────────

@app.route("/api/ripple", methods=["POST"])
def ripple():
    """
    Input:  corridor, impact_score
    Output: list of affected corridors with impact, delay, diversion
    """
    data = request.get_json(force=True)
    corridor = data.get("corridor", "Non-corridor")
    impact_score = float(data.get("impact_score", 50))

    affected = engine.compute_ripple_effect(corridor, impact_score)
    return jsonify({
        "source_corridor": corridor,
        "impact_score": impact_score,
        "affected_corridors": affected,
        "total_affected": len(affected),
    })


# ────────────────────────────────────────────────────────────────
# API: Post-Event Evaluation (Phase 10)
# ────────────────────────────────────────────────────────────────

@app.route("/api/post_event/record", methods=["POST"])
def post_event_record():
    """Record actual event outcome."""
    data = request.get_json(force=True)
    event_id = data.get("event_id")
    if not event_id:
        return jsonify({"error": "event_id is required"}), 400

    result = post_event_engine.record_outcome(
        event_id=event_id,
        actual_severity=data.get("actual_severity", "Moderate"),
        actual_duration=int(data.get("actual_duration", 60)),
        actual_closure=bool(data.get("actual_closure", False)),
        officers_used=int(data.get("officers_used", 0)),
        barricades_used=int(data.get("barricades_used", 0)),
        notes=data.get("notes", ""),
    )
    return jsonify(result)


@app.route("/api/post_event/evaluate/<event_id>", methods=["GET"])
def post_event_evaluate(event_id):
    """Get evaluation report for an event."""
    result = post_event_engine.evaluate_event(event_id)
    return jsonify(result)


@app.route("/api/post_event/history", methods=["GET"])
def post_event_history():
    """List all stored events with their status."""
    return jsonify(post_event_engine.get_history())


# ────────────────────────────────────────────────────────────────
# API: Calibration / Continuous Learning (Phase 11)
# ────────────────────────────────────────────────────────────────

@app.route("/api/calibration/weights", methods=["GET"])
def calibration_weights():
    """Get current calibration weights."""
    return jsonify(calibration_engine.get_all_weights())


@app.route("/api/calibration/recalibrate", methods=["POST"])
def calibration_recalibrate():
    """Trigger recalibration from post-event data."""
    evaluations = post_event_engine.get_all_evaluations()
    result = calibration_engine.recalibrate(evaluations)
    return jsonify(result)


@app.route("/api/calibration/insights", methods=["GET"])
def calibration_insights():
    """Get calibration insights and history."""
    return jsonify(calibration_engine.get_insights())


# ────────────────────────────────────────────────────────────────
# API: Normalisation Time (PRESERVED)
# ────────────────────────────────────────────────────────────────

@app.route("/api/normalisation_time", methods=["POST"])
def normalisation_time():
    data = request.get_json(force=True)
    result = engine.predict_normalisation_time(
        cause=data.get("event_cause", "vehicle_breakdown"),
        corridor=data.get("corridor", "Non-corridor"),
        hour=int(data.get("hour", 9)),
        day=data.get("day", "Monday"),
    )
    return jsonify(result)


# ────────────────────────────────────────────────────────────────
# API: Heatmap Data (PRESERVED)
# ────────────────────────────────────────────────────────────────

@app.route("/api/heatmap", methods=["GET"])
def heatmap():
    """Returns [lat, lon, weight] list for Leaflet heatmap."""
    return jsonify(engine.get_heatmap_data())


# ────────────────────────────────────────────────────────────────
# API: Hotspots (PRESERVED)
# ────────────────────────────────────────────────────────────────

@app.route("/api/hotspots", methods=["GET"])
def hotspots():
    return jsonify(engine.get_hotspots())


# ────────────────────────────────────────────────────────────────
# API: Corridors List (PRESERVED)
# ────────────────────────────────────────────────────────────────

@app.route("/api/corridors", methods=["GET"])
def corridors():
    return jsonify(engine.get_corridors())


# ────────────────────────────────────────────────────────────────
# API: Event Causes List
# ────────────────────────────────────────────────────────────────

@app.route("/api/event_causes", methods=["GET"])
def event_causes():
    causes = sorted(engine.df["event_cause"].dropna().unique().tolist())
    return jsonify(causes)


# ────────────────────────────────────────────────────────────────
# API: Police Stations List
# ────────────────────────────────────────────────────────────────

@app.route("/api/police_stations", methods=["GET"])
def police_stations():
    stations = sorted(
        engine.df["police_station"].dropna()
        .replace("No Police Station", "Unknown")
        .unique().tolist()
    )
    return jsonify(stations)


# ────────────────────────────────────────────────────────────────
# API: Timeline / Chart Data (PRESERVED)
# ────────────────────────────────────────────────────────────────

@app.route("/api/timeline", methods=["GET"])
def timeline():
    return jsonify(engine.get_timeline_data())


# ────────────────────────────────────────────────────────────────
# API: Summary Stats (PRESERVED)
# ────────────────────────────────────────────────────────────────

@app.route("/api/stats", methods=["GET"])
def stats():
    return jsonify(engine.get_summary_stats())


# ────────────────────────────────────────────────────────────────
# API: Corridor Risk Table (PRESERVED)
# ────────────────────────────────────────────────────────────────

@app.route("/api/corridor_risks", methods=["GET"])
def corridor_risks():
    return jsonify(engine.get_corridor_risk_table())


# ────────────────────────────────────────────────────────────────
# API: Model Info
# ────────────────────────────────────────────────────────────────

@app.route("/api/model_info", methods=["GET"])
def model_info():
    """Get ML model information and feature importances."""
    return jsonify({
        "model_available": closure_predictor.is_available,
        "model_type": "RandomForestClassifier",
        "metrics": closure_predictor.metrics,
        "feature_importances": closure_predictor.get_feature_importances(),
        "traffic_context_available": traffic_context.is_available,
    })


# ────────────────────────────────────────────────────────────────
# Utility: Corridor Centroids
# ────────────────────────────────────────────────────────────────

def _get_corridor_centroids():
    return {
        "Tumkur Road": [13.028, 77.524],
        "Bellary Road 1": [13.003, 77.589],
        "Bellary Road 2": [13.050, 77.593],
        "ORR East 1": [12.946, 77.698],
        "ORR East 2": [12.969, 77.700],
        "ORR West 1": [12.945, 77.523],
        "ORR North 1": [13.025, 77.645],
        "ORR North 2": [13.041, 77.584],
        "CBD 1": [12.975, 77.600],
        "CBD 2": [12.980, 77.605],
        "Mysore Road": [12.955, 77.536],
        "Bannerghata Road": [12.916, 77.600],
        "Hosur Road": [12.908, 77.629],
        "Magadi Road": [12.976, 77.543],
        "Old Madras Road": [12.976, 77.625],
        "West of Chord Road": [12.974, 77.545],
        "IRR(Thanisandra road)": [13.053, 77.629],
        "Non-corridor": [12.972, 77.595],
    }


# ────────────────────────────────────────────────────────────────
# Run
# ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True, port=5001, host="0.0.0.0")
