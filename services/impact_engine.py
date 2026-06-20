"""
Impact Engine — Extended Impact Scoring with Explainability
Bengaluru Traffic Police — EventWise

Wraps TrafficDataEngine.predict() with ML closure prediction,
explainability breakdown, and model confidence scoring.
"""


class ImpactEngine:
    """Extended impact scoring with full explainability."""

    # Severity weights (from Astram data analysis)
    EVENT_SEVERITY = {
        "accident": 9, "vip_movement": 8, "protest": 8,
        "procession": 7, "public_event": 7, "construction": 6,
        "congestion": 6, "tree_fall": 5, "water_logging": 5,
        "vehicle_breakdown": 4, "road_conditions": 4, "pot_holes": 3,
        "debris": 3, "fog_low_visibility": 4, "others": 3, "test_demo": 1,
    }

    CORRIDOR_PRIORITY = {
        "Tumkur Road": 9, "Bellary Road 1": 9, "Bellary Road 2": 8,
        "ORR East 1": 9, "ORR East 2": 8, "ORR West 1": 8,
        "ORR North 1": 8, "ORR North 2": 7, "CBD 1": 10, "CBD 2": 10,
        "Mysore Road": 8, "Bannerghata Road": 8, "Hosur Road": 8,
        "Magadi Road": 7, "Old Madras Road": 7, "West of Chord Road": 7,
        "IRR(Thanisandra road)": 6, "Non-corridor": 3,
    }

    PEAK_HOURS = {7, 8, 9, 17, 18, 19, 20}
    NEAR_PEAK_HOURS = {6, 10, 16, 21}

    def __init__(self, traffic_engine, closure_predictor, calibration_engine=None):
        """
        Args:
            traffic_engine: TrafficDataEngine instance
            closure_predictor: ClosurePredictor instance
            calibration_engine: FeedbackCalibrationEngine instance (optional)
        """
        self.engine = traffic_engine
        self.closure_predictor = closure_predictor
        self.calibration_engine = calibration_engine

    def compute_impact(
        self,
        event_cause: str,
        corridor: str,
        day: str,
        hour: int,
        lat: float = None,
        lon: float = None,
        police_station: str = "Unknown",
        event_type: str = "unplanned",
        priority: str = "High",
    ) -> dict:
        """
        Compute impact score with full explainability.

        Returns dict with:
            impact_score, risk_category, closure_probability, confidence,
            explanation (factor breakdown), and all resource recommendations.
        """
        event_cause = event_cause.strip().lower()
        corridor = corridor.strip()

        # ── ML Closure Prediction ─────────────────────────────────
        weekday = self._day_to_weekday(day)
        month = self._current_month()
        is_peak = hour in self.PEAK_HOURS
        priority_num = 2 if priority == "High" else 1

        closure_result = self.closure_predictor.predict_closure_probability(
            event_cause=event_cause,
            corridor=corridor,
            police_station=police_station,
            hour=hour,
            weekday=weekday,
            month=month,
            priority=priority_num,
            is_peak=is_peak,
            event_type=event_type,
        )

        closure_prob = closure_result["closure_probability"]

        # ── Impact Score Computation ──────────────────────────────
        severity = self.EVENT_SEVERITY.get(event_cause, 3) / 10.0
        corridor_risk = self.CORRIDOR_PRIORITY.get(corridor, 5) / 10.0

        hour_mult = 1.5 if hour in self.PEAK_HOURS else (
            1.2 if hour in self.NEAR_PEAK_HOURS else 1.0
        )
        weekend_mult = 0.85 if day in ("Saturday", "Sunday") else 1.0

        # Historical frequency factor
        cs = self.engine.corridor_stats.get(corridor, {})
        hist_count = cs.get("count", 10)
        freq_factor = min(hist_count / 500, 0.3)

        # Individual component scores (for explainability)
        severity_score = severity * 35
        corridor_score = corridor_risk * 25
        closure_score = closure_prob * 20
        frequency_score = freq_factor * 10
        temporal_score = (hour_mult - 1.0) * 10

        raw_score = (
            severity_score + corridor_score + closure_score +
            frequency_score + temporal_score
        ) * weekend_mult

        # Apply calibration if available
        calibration_mult = 1.0
        if self.calibration_engine:
            calibration_mult = self.calibration_engine.get_calibration_multiplier(event_cause)
            raw_score *= calibration_mult

        impact_score = round(min(max(raw_score, 0), 100), 1)

        # ── Risk Category ─────────────────────────────────────────
        if impact_score >= 72:
            risk_category = "Critical"
            risk_color = "#FF2D2D"
            risk_action = "Immediate Intervention Required"
        elif impact_score >= 50:
            risk_category = "High"
            risk_color = "#FF8C00"
            risk_action = "Pre-emptive Deployment Recommended"
        elif impact_score >= 28:
            risk_category = "Moderate"
            risk_color = "#FFC200"
            risk_action = "Standard Monitoring Advised"
        else:
            risk_category = "Low"
            risk_color = "#00C851"
            risk_action = "Routine Operations"

        # ── Confidence Score ──────────────────────────────────────
        # Based on historical sample density + ML confidence
        cause_count = len(self.engine.df[self.engine.df["event_cause"] == event_cause])
        corridor_count = hist_count
        sample_confidence = min(cause_count / 100, 1.0) * 0.5 + min(corridor_count / 50, 1.0) * 0.5
        ml_confidence = closure_result.get("confidence_score", 0.5)
        overall_confidence = round((sample_confidence * 0.4 + ml_confidence * 0.6), 2)

        if overall_confidence >= 0.7:
            confidence_label = "High"
        elif overall_confidence >= 0.4:
            confidence_label = "Medium"
        else:
            confidence_label = "Low"

        # ── Explainability ────────────────────────────────────────
        total_raw = severity_score + corridor_score + closure_score + frequency_score + temporal_score
        explanation = {
            "event_severity": {
                "label": f"Event Type: {event_cause.replace('_', ' ').title()}",
                "score": round(severity_score, 1),
                "weight_pct": round(severity_score / max(total_raw, 1) * 100, 1),
                "detail": f"Severity rating: {self.EVENT_SEVERITY.get(event_cause, 3)}/10"
            },
            "corridor_risk": {
                "label": f"Corridor: {corridor}",
                "score": round(corridor_score, 1),
                "weight_pct": round(corridor_score / max(total_raw, 1) * 100, 1),
                "detail": f"Priority rating: {self.CORRIDOR_PRIORITY.get(corridor, 5)}/10"
            },
            "closure_risk": {
                "label": "Road Closure Probability",
                "score": round(closure_score, 1),
                "weight_pct": round(closure_score / max(total_raw, 1) * 100, 1),
                "detail": f"ML predicted: {closure_prob*100:.1f}% (Model: {'RF' if closure_result['model_used'] else 'Historical'})"
            },
            "historical_frequency": {
                "label": "Historical Frequency",
                "score": round(frequency_score, 1),
                "weight_pct": round(frequency_score / max(total_raw, 1) * 100, 1),
                "detail": f"{hist_count} historical incidents on this corridor"
            },
            "temporal_factor": {
                "label": f"Temporal: {day} {hour:02d}:00",
                "score": round(temporal_score, 1),
                "weight_pct": round(temporal_score / max(total_raw, 1) * 100, 1),
                "detail": f"{'Peak Hour' if hour in self.PEAK_HOURS else 'Near Peak' if hour in self.NEAR_PEAK_HOURS else 'Off Peak'} × {'Weekend' if day in ('Saturday','Sunday') else 'Weekday'}"
            },
        }

        if calibration_mult != 1.0:
            explanation["calibration"] = {
                "label": "Feedback Calibration",
                "score": round((calibration_mult - 1.0) * impact_score, 1),
                "weight_pct": round((calibration_mult - 1.0) * 100, 1),
                "detail": f"Calibration multiplier: {calibration_mult:.3f} (from post-event feedback)"
            }

        # ── Normalisation Time ────────────────────────────────────
        norm_time = self.engine.predict_normalisation_time(event_cause, corridor, hour, day)

        # ── Hotspot Classification ────────────────────────────────
        if lat and lon:
            hotspot_cat = self.engine._classify_hotspot(lat, lon)
        else:
            hotspot_cat = self.engine._classify_hotspot_by_corridor(corridor)

        return {
            "impact_score": impact_score,
            "risk_category": risk_category,
            "risk_color": risk_color,
            "risk_action": risk_action,
            "closure_probability": round(closure_prob * 100, 1),
            "closure_confidence": closure_result["confidence"],
            "closure_model_used": closure_result["model_used"],
            "confidence_score": overall_confidence,
            "confidence_label": confidence_label,
            "explanation": explanation,
            "normalisation_time_min": norm_time,
            "hotspot_category": hotspot_cat,
            "event_cause": event_cause,
            "corridor": corridor,
            "day": day,
            "hour": hour,
            "priority": priority,
            "event_type": event_type,
            "police_station": police_station,
            "calibration_applied": calibration_mult != 1.0,
        }

    def _day_to_weekday(self, day: str) -> int:
        """Convert day name to weekday number (0=Monday)."""
        days = {
            "Monday": 0, "Tuesday": 1, "Wednesday": 2,
            "Thursday": 3, "Friday": 4, "Saturday": 5, "Sunday": 6
        }
        return days.get(day, 0)

    def _current_month(self) -> int:
        """Get current month number."""
        from datetime import datetime
        return datetime.now().month
