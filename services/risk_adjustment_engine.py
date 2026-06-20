"""
Risk Adjustment Engine — Traffic Context Fusion Engine
Bengaluru Traffic Police — EventWise

Fuses historical predictions with real-time traffic context
from MapMyIndia to produce adjusted risk assessments.

Note: This is a rule-based fusion engine, not an AI/ML model.
Labeled as "Traffic Context Fusion Engine" per design guidance.
"""


class RiskAdjustmentEngine:
    """Fuses historical intelligence with live traffic context."""

    def adjust(self, historical_prediction: dict, live_context: dict) -> dict:
        """
        Adjust historical prediction using live traffic context.

        Args:
            historical_prediction: Output from ImpactEngine.compute_impact()
            live_context: Output from TrafficContextService.get_traffic_context()

        Returns:
            Adjusted prediction with all fields updated + adjustment explanation
        """
        result = dict(historical_prediction)

        if not live_context:
            result["live_context"] = None
            result["live_context_available"] = False
            result["adjustment_applied"] = False
            result["adjustment_explanation"] = "No live traffic data available — using historical prediction only."
            return result

        # ── Compute Adjustment Multipliers ─────────────────────────
        congestion_index = live_context.get("congestion_index", 50)
        average_speed = live_context.get("average_speed", 25)
        nearby_incidents = live_context.get("nearby_incidents", 0)

        # Congestion multiplier: 50 is baseline
        # Heavy congestion (80) → 1.3x, Light (20) → 0.7x
        congestion_mult = 1.0 + (congestion_index - 50) / 100.0

        # Speed multiplier: 30 km/h is baseline
        # Very slow (10) → 1.5x, Fast (50) → 0.8x
        speed_mult = max(0.8, min(1.5, 30.0 / max(average_speed, 5)))

        # Incident amplifier
        incident_mult = 1.0 + min(nearby_incidents * 0.05, 0.2)

        # Combined adjustment (weighted)
        adjustment = (
            0.6 +
            0.2 * congestion_mult +
            0.15 * speed_mult +
            0.05 * incident_mult
        )

        # Clamp adjustment range to 0.7x - 1.5x
        adjustment = max(0.7, min(1.5, adjustment))

        # ── Apply Adjustments ──────────────────────────────────────
        original_impact = historical_prediction["impact_score"]
        adjusted_impact = round(min(max(original_impact * adjustment, 0), 100), 1)

        # Adjust closure probability
        original_closure = historical_prediction["closure_probability"]
        adjusted_closure = round(min(original_closure * adjustment, 100), 1)

        result["impact_score"] = adjusted_impact
        result["closure_probability"] = adjusted_closure
        result["original_impact_score"] = original_impact
        result["original_closure_probability"] = original_closure

        # ── Re-classify Risk ───────────────────────────────────────
        if adjusted_impact >= 72:
            result["risk_category"] = "Critical"
            result["risk_color"] = "#FF2D2D"
            result["risk_action"] = "Immediate Intervention Required"
        elif adjusted_impact >= 50:
            result["risk_category"] = "High"
            result["risk_color"] = "#FF8C00"
            result["risk_action"] = "Pre-emptive Deployment Recommended"
        elif adjusted_impact >= 28:
            result["risk_category"] = "Moderate"
            result["risk_color"] = "#FFC200"
            result["risk_action"] = "Standard Monitoring Advised"
        else:
            result["risk_category"] = "Low"
            result["risk_color"] = "#00C851"
            result["risk_action"] = "Routine Operations"

        # ── Adjustment Explanation ─────────────────────────────────
        change = adjusted_impact - original_impact
        direction = "increased" if change > 0 else "decreased" if change < 0 else "unchanged"

        result["live_context"] = live_context
        result["live_context_available"] = True
        result["adjustment_applied"] = True
        result["adjustment_factor"] = round(adjustment, 3)
        result["impact_change"] = round(change, 1)
        result["adjustment_explanation"] = (
            f"Impact {direction} by {abs(change):.1f} points. "
            f"Live congestion index: {congestion_index}/100, "
            f"Average speed: {average_speed} km/h, "
            f"Nearby incidents: {nearby_incidents}."
        )
        result["adjustment_breakdown"] = {
            "congestion_factor": {
                "value": congestion_index,
                "multiplier": round(congestion_mult, 3),
                "label": live_context.get("traffic_density", "Unknown"),
            },
            "speed_factor": {
                "value": average_speed,
                "multiplier": round(speed_mult, 3),
                "label": f"{average_speed} km/h",
            },
            "incident_factor": {
                "value": nearby_incidents,
                "multiplier": round(incident_mult, 3),
                "label": f"{nearby_incidents} nearby incidents",
            },
            "combined_adjustment": round(adjustment, 3),
        }

        return result
