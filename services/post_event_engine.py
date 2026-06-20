"""
Post-Event Evaluation Engine
Bengaluru Traffic Police — EventWise

Compares predictions with actual outcomes to generate:
- Prediction accuracy scores
- Resource effectiveness reports
- Event report cards (A/B/C/D/F grading)
"""
import os
import json
import uuid
from datetime import datetime


DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data"
)
OUTCOMES_FILE = os.path.join(DATA_DIR, "event_outcomes.json")


class PostEventEngine:
    """Post-event evaluation and report card generation."""

    def __init__(self):
        self.outcomes = self._load_outcomes()

    def _load_outcomes(self) -> dict:
        """Load stored outcomes from disk."""
        os.makedirs(DATA_DIR, exist_ok=True)
        if os.path.exists(OUTCOMES_FILE):
            try:
                with open(OUTCOMES_FILE, "r") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_outcomes(self):
        """Persist outcomes to disk."""
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(OUTCOMES_FILE, "w") as f:
            json.dump(self.outcomes, f, indent=2, default=str)

    def store_prediction(self, prediction: dict) -> str:
        """
        Store a prediction for later evaluation.
        Returns event_id.
        """
        event_id = f"EVT-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"

        self.outcomes[event_id] = {
            "event_id": event_id,
            "timestamp": datetime.now().isoformat(),
            "prediction": {
                "impact_score": prediction.get("impact_score"),
                "risk_category": prediction.get("risk_category"),
                "closure_probability": prediction.get("closure_probability"),
                "officers_recommended": prediction.get("resources", {}).get("officers", 0),
                "barricades_recommended": prediction.get("resources", {}).get("barricades", 0),
                "normalisation_time": prediction.get("normalisation_time_min", {}).get("estimate_min", 0),
                "event_cause": prediction.get("event_cause"),
                "corridor": prediction.get("corridor"),
                "day": prediction.get("day"),
                "hour": prediction.get("hour"),
            },
            "actual": None,
            "evaluation": None,
        }
        self._save_outcomes()
        return event_id

    def record_outcome(
        self,
        event_id: str,
        actual_severity: str,
        actual_duration: int,
        actual_closure: bool,
        officers_used: int,
        barricades_used: int,
        notes: str = "",
    ) -> dict:
        """
        Record actual outcome for a stored prediction.

        Returns evaluation result.
        """
        if event_id not in self.outcomes:
            return {"error": f"Event {event_id} not found"}

        self.outcomes[event_id]["actual"] = {
            "severity": actual_severity,
            "duration_min": actual_duration,
            "road_closure": actual_closure,
            "officers_used": officers_used,
            "barricades_used": barricades_used,
            "notes": notes,
            "recorded_at": datetime.now().isoformat(),
        }

        evaluation = self._evaluate(event_id)
        self.outcomes[event_id]["evaluation"] = evaluation
        self._save_outcomes()
        return evaluation

    def _evaluate(self, event_id: str) -> dict:
        """Generate evaluation comparing prediction vs actual."""
        entry = self.outcomes[event_id]
        pred = entry["prediction"]
        actual = entry["actual"]

        if not actual:
            return {"error": "No actual outcome recorded"}

        # ── Severity Accuracy ─────────────────────────────────────
        severity_map = {"Low": 1, "Moderate": 2, "High": 3, "Critical": 4}
        pred_sev = severity_map.get(pred["risk_category"], 2)
        actual_sev = severity_map.get(actual["severity"], 2)
        severity_delta = abs(pred_sev - actual_sev)
        severity_accuracy = max(0, 100 - severity_delta * 25)

        # ── Duration Accuracy ─────────────────────────────────────
        pred_duration = pred.get("normalisation_time", 60)
        actual_duration = actual["duration_min"]
        if actual_duration > 0:
            duration_ratio = min(pred_duration, actual_duration) / max(pred_duration, actual_duration)
            duration_accuracy = round(duration_ratio * 100, 1)
        else:
            duration_accuracy = 50.0

        # ── Closure Accuracy ──────────────────────────────────────
        pred_closure_likely = pred["closure_probability"] > 50
        actual_closure = actual["road_closure"]
        closure_correct = pred_closure_likely == actual_closure
        closure_accuracy = 100 if closure_correct else 0

        # ── Resource Accuracy ─────────────────────────────────────
        officers_pred = pred["officers_recommended"]
        officers_actual = actual["officers_used"]
        officers_delta = abs(officers_pred - officers_actual)
        officers_accuracy = max(0, 100 - officers_delta * 10)

        barricades_pred = pred["barricades_recommended"]
        barricades_actual = actual["barricades_used"]
        barricades_delta = abs(barricades_pred - barricades_actual)
        barricades_accuracy = max(0, 100 - barricades_delta * 8)

        resource_accuracy = round((officers_accuracy + barricades_accuracy) / 2, 1)

        # ── Overall Score ─────────────────────────────────────────
        overall = round(
            severity_accuracy * 0.30 +
            duration_accuracy * 0.20 +
            closure_accuracy * 0.20 +
            resource_accuracy * 0.30,
            1
        )

        # Grade
        if overall >= 85:
            grade = "A"
        elif overall >= 70:
            grade = "B"
        elif overall >= 55:
            grade = "C"
        elif overall >= 40:
            grade = "D"
        else:
            grade = "F"

        return {
            "event_id": event_id,
            "overall_score": overall,
            "grade": grade,
            "severity_accuracy": severity_accuracy,
            "severity_detail": {
                "predicted": pred["risk_category"],
                "actual": actual["severity"],
                "delta": severity_delta,
            },
            "duration_accuracy": duration_accuracy,
            "duration_detail": {
                "predicted_min": pred_duration,
                "actual_min": actual_duration,
            },
            "closure_accuracy": closure_accuracy,
            "closure_detail": {
                "predicted_likely": pred_closure_likely,
                "predicted_probability": pred["closure_probability"],
                "actual": actual_closure,
                "correct": closure_correct,
            },
            "resource_accuracy": resource_accuracy,
            "resource_detail": {
                "officers": {
                    "predicted": officers_pred,
                    "actual": officers_actual,
                    "delta": officers_delta,
                    "accuracy": officers_accuracy,
                },
                "barricades": {
                    "predicted": barricades_pred,
                    "actual": barricades_actual,
                    "delta": barricades_delta,
                    "accuracy": barricades_accuracy,
                },
            },
            "recommendation_drift": round(100 - overall, 1),
        }

    def evaluate_event(self, event_id: str) -> dict:
        """Get evaluation for a specific event."""
        if event_id not in self.outcomes:
            return {"error": f"Event {event_id} not found"}

        entry = self.outcomes[event_id]
        if entry.get("evaluation"):
            return entry["evaluation"]

        if entry.get("actual"):
            return self._evaluate(event_id)

        return {"error": "No actual outcome recorded yet"}

    def get_history(self) -> list:
        """Get all stored events with their status."""
        history = []
        for eid, entry in sorted(
            self.outcomes.items(),
            key=lambda x: x[1].get("timestamp", ""),
            reverse=True,
        ):
            history.append({
                "event_id": eid,
                "timestamp": entry.get("timestamp"),
                "event_cause": entry["prediction"].get("event_cause"),
                "corridor": entry["prediction"].get("corridor"),
                "predicted_impact": entry["prediction"].get("impact_score"),
                "has_outcome": entry.get("actual") is not None,
                "grade": entry["evaluation"].get("grade") if entry.get("evaluation") else None,
                "overall_score": entry["evaluation"].get("overall_score") if entry.get("evaluation") else None,
            })
        return history

    def get_all_evaluations(self) -> list:
        """Get all completed evaluations for calibration engine."""
        evals = []
        for eid, entry in self.outcomes.items():
            if entry.get("evaluation") and entry.get("actual"):
                evals.append({
                    "event_id": eid,
                    "prediction": entry["prediction"],
                    "actual": entry["actual"],
                    "evaluation": entry["evaluation"],
                })
        return evals
