"""
Feedback Calibration Engine — Operational Feedback Engine
Bengaluru Traffic Police — EventWise

Analyzes prediction-vs-outcome history to adjust event-type-specific
multipliers. Improves future recommendation quality over time.

This is a Continuous Learning Layer — NOT Reinforcement Learning.
Labeled as "Operational Feedback Engine" per design guidance.
"""
import os
import json
from collections import defaultdict


DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data"
)
WEIGHTS_FILE = os.path.join(DATA_DIR, "calibration_weights.json")


class FeedbackCalibrationEngine:
    """
    Operational Feedback Engine — adjusts prediction weights
    based on post-event outcome analysis.
    """

    # Default multiplier for all event types
    DEFAULT_MULTIPLIER = 1.0

    # How much to adjust per feedback cycle (conservative)
    LEARNING_RATE = 0.05

    # Maximum adjustment range (0.7x to 1.3x)
    MIN_MULT = 0.70
    MAX_MULT = 1.30

    def __init__(self):
        self.weights = self._load_weights()
        self.calibration_log = self.weights.get("_log", [])

    def _load_weights(self) -> dict:
        """Load calibration weights from disk."""
        os.makedirs(DATA_DIR, exist_ok=True)
        if os.path.exists(WEIGHTS_FILE):
            try:
                with open(WEIGHTS_FILE, "r") as f:
                    return json.load(f)
            except Exception:
                return {"_log": []}
        return {"_log": []}

    def _save_weights(self):
        """Persist weights to disk."""
        os.makedirs(DATA_DIR, exist_ok=True)
        self.weights["_log"] = self.calibration_log[-50:]  # Keep last 50 entries
        with open(WEIGHTS_FILE, "w") as f:
            json.dump(self.weights, f, indent=2)

    def get_calibration_multiplier(self, event_cause: str) -> float:
        """Get current calibration multiplier for an event type."""
        return self.weights.get(event_cause.strip().lower(), self.DEFAULT_MULTIPLIER)

    def get_all_weights(self) -> dict:
        """Get all current calibration weights."""
        return {
            k: v for k, v in self.weights.items()
            if not k.startswith("_")
        }

    def recalibrate(self, evaluations: list) -> dict:
        """
        Recalibrate weights based on post-event evaluations.

        Args:
            evaluations: List from PostEventEngine.get_all_evaluations()

        Returns:
            Calibration report with changes made.
        """
        if not evaluations:
            return {
                "status": "no_data",
                "message": "No completed evaluations available for calibration.",
                "changes": [],
            }

        # Group evaluations by event cause
        cause_errors = defaultdict(list)
        for ev in evaluations:
            cause = ev["prediction"].get("event_cause", "unknown")
            pred_impact = ev["prediction"].get("impact_score", 50)
            actual_severity = ev["actual"].get("severity", "Moderate")

            # Map actual severity to approximate impact range
            severity_map = {"Low": 20, "Moderate": 45, "High": 65, "Critical": 85}
            actual_approx = severity_map.get(actual_severity, 45)

            # Error: positive = overestimated, negative = underestimated
            error = pred_impact - actual_approx
            cause_errors[cause].append(error)

        # Compute adjustments
        changes = []
        for cause, errors in cause_errors.items():
            if len(errors) < 2:
                continue  # Need at least 2 data points

            avg_error = sum(errors) / len(errors)
            current_mult = self.get_calibration_multiplier(cause)

            # If consistently overestimating (avg_error > 0) → decrease multiplier
            # If consistently underestimating (avg_error < 0) → increase multiplier
            adjustment = -avg_error / 100.0 * self.LEARNING_RATE * 10

            new_mult = round(
                max(self.MIN_MULT, min(self.MAX_MULT, current_mult + adjustment)),
                4
            )

            if abs(new_mult - current_mult) > 0.001:
                self.weights[cause] = new_mult
                direction = "decreased" if adjustment < 0 else "increased"
                changes.append({
                    "event_cause": cause,
                    "previous_multiplier": current_mult,
                    "new_multiplier": new_mult,
                    "adjustment": round(adjustment, 4),
                    "direction": direction,
                    "avg_error": round(avg_error, 1),
                    "sample_count": len(errors),
                    "reason": (
                        f"{cause.replace('_',' ').title()} was consistently "
                        f"{'overestimated' if avg_error > 0 else 'underestimated'} "
                        f"by {abs(avg_error):.1f} points across {len(errors)} events."
                    ),
                })

        # Log calibration event
        from datetime import datetime
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "evaluations_processed": len(evaluations),
            "changes_made": len(changes),
            "changes": changes,
        }
        self.calibration_log.append(log_entry)
        self._save_weights()

        return {
            "status": "complete",
            "message": f"Calibration complete. Processed {len(evaluations)} evaluations, made {len(changes)} adjustments.",
            "changes": changes,
            "current_weights": self.get_all_weights(),
        }

    def get_insights(self) -> dict:
        """Get calibration insights and history."""
        return {
            "current_weights": self.get_all_weights(),
            "calibration_count": len(self.calibration_log),
            "recent_calibrations": self.calibration_log[-10:],
            "weight_summary": [
                {
                    "event_cause": k,
                    "multiplier": v,
                    "direction": "↑ boosted" if v > 1.0 else "↓ dampened" if v < 1.0 else "— neutral",
                    "adjustment_pct": round((v - 1.0) * 100, 1),
                }
                for k, v in self.get_all_weights().items()
            ],
        }
