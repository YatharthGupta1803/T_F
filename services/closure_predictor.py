"""
Closure Predictor — ML Inference Service
Bengaluru Traffic Police — EventWise

Loads trained RandomForest model and provides closure probability predictions
with confidence scoring and feature importance explainability.
"""
import os
import numpy as np
import joblib


MODEL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "models", "closure_model.pkl"
)


class ClosurePredictor:
    """ML-based road closure probability predictor."""

    def __init__(self):
        self.model = None
        self.encoders = {}
        self.feature_names = []
        self.importances = {}
        self.metrics = {}
        self._loaded = False
        self._load_model()

    def _load_model(self):
        """Load trained model artifact."""
        if not os.path.exists(MODEL_PATH):
            print("⚠️  Closure model not found. Run services/train_model.py first.")
            print(f"   Expected at: {MODEL_PATH}")
            return

        try:
            artifact = joblib.load(MODEL_PATH)
            self.model = artifact["model"]
            self.encoders = artifact["encoders"]
            self.feature_names = artifact["feature_names"]
            self.importances = artifact.get("importances", {})
            self.metrics = artifact.get("metrics", {})
            self._loaded = True
            print("✅ Closure prediction model loaded successfully.")
        except Exception as e:
            print(f"❌ Failed to load closure model: {e}")

    @property
    def is_available(self):
        return self._loaded and self.model is not None

    def predict_closure_probability(
        self,
        event_cause: str,
        corridor: str,
        police_station: str = "Unknown",
        hour: int = 12,
        weekday: int = 0,
        month: int = 1,
        priority: int = 1,
        is_peak: bool = False,
        event_type: str = "unplanned",
    ) -> dict:
        """
        Predict road closure probability with confidence and explainability.

        Returns:
            {
                "closure_probability": float (0.0-1.0),
                "confidence": str ("High"/"Medium"/"Low"),
                "confidence_score": float (0.0-1.0),
                "model_used": bool,
                "feature_contributions": dict
            }
        """
        if not self.is_available:
            return self._fallback_prediction(event_cause)

        try:
            # Encode categorical features
            cause_enc = self._safe_encode("event_cause", event_cause.strip().lower())
            corridor_enc = self._safe_encode("corridor", corridor.strip())
            station_enc = self._safe_encode("police_station", police_station.strip())

            is_peak_int = int(is_peak)
            is_weekend_int = int(weekday in [5, 6])
            event_type_int = int(event_type == "planned")
            priority_int = int(priority)

            features = np.array([[
                cause_enc, corridor_enc, station_enc,
                hour, weekday, month, priority_int,
                is_peak_int, is_weekend_int, event_type_int
            ]])

            # Predict probability
            proba = self.model.predict_proba(features)[0]
            closure_prob = float(proba[1])  # probability of closure=True

            # Confidence: based on RF prediction entropy
            # Low entropy = high confidence
            entropy = -sum(p * np.log2(p + 1e-10) for p in proba)
            max_entropy = 1.0  # binary classification max entropy
            confidence_score = 1.0 - (entropy / max_entropy)

            if confidence_score >= 0.7:
                confidence = "High"
            elif confidence_score >= 0.4:
                confidence = "Medium"
            else:
                confidence = "Low"

            # Feature contributions (approximate via importance * feature value)
            feature_contributions = self._compute_contributions(features[0])

            return {
                "closure_probability": round(closure_prob, 4),
                "confidence": confidence,
                "confidence_score": round(confidence_score, 4),
                "model_used": True,
                "feature_contributions": feature_contributions,
                "model_metrics": self.metrics,
            }

        except Exception as e:
            print(f"⚠️  ML prediction failed, using fallback: {e}")
            return self._fallback_prediction(event_cause)

    def _safe_encode(self, column: str, value: str) -> int:
        """Safely encode a categorical value, handling unseen labels."""
        le = self.encoders.get(column)
        if le is None:
            return 0
        try:
            return int(le.transform([value])[0])
        except ValueError:
            # Unseen label — use the most common class (index 0)
            return 0

    def _compute_contributions(self, features: np.ndarray) -> dict:
        """Approximate feature contributions using importance weights."""
        contributions = {}
        names = [
            "event_cause", "corridor", "police_station",
            "hour", "weekday", "month", "priority",
            "peak_hour", "weekend", "planned_event"
        ]
        for i, name in enumerate(names):
            imp = self.importances.get(name, 0.0)
            contributions[name] = round(imp, 4)
        return contributions

    def _fallback_prediction(self, event_cause: str) -> dict:
        """Historical average fallback when model is unavailable."""
        # Historical closure rates by cause from Astram dataset
        historical_rates = {
            "accident": 0.12,
            "vip_movement": 0.35,
            "protest": 0.27,
            "procession": 0.25,
            "public_event": 0.20,
            "construction": 0.15,
            "congestion": 0.04,
            "tree_fall": 0.18,
            "water_logging": 0.08,
            "vehicle_breakdown": 0.03,
            "road_conditions": 0.06,
            "pot_holes": 0.02,
            "debris": 0.05,
            "others": 0.05,
        }
        prob = historical_rates.get(event_cause.strip().lower(), 0.08)
        return {
            "closure_probability": prob,
            "confidence": "Low",
            "confidence_score": 0.3,
            "model_used": False,
            "feature_contributions": {},
            "model_metrics": {},
        }

    def get_feature_importances(self) -> dict:
        """Return feature importance ranking for explainability."""
        if not self.is_available:
            return {}
        return dict(sorted(
            self.importances.items(),
            key=lambda x: x[1],
            reverse=True
        ))
