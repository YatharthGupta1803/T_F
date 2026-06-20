"""
Forecast Engine — Hourly Impact Timeline Generator
Bengaluru Traffic Police — EventWise

Generates hourly impact forecasts by reusing the existing prediction engine.
No separate model — just Predict() across future hours.
"""


class ForecastEngine:
    """Generates hourly impact timeline forecasts."""

    def __init__(self, impact_engine):
        self.impact_engine = impact_engine

    def generate_forecast(
        self,
        event_cause: str,
        corridor: str,
        day: str,
        start_hour: int,
        duration_hours: int = 8,
        police_station: str = "Unknown",
        event_type: str = "unplanned",
        priority: str = "High",
    ) -> dict:
        """
        Generate hourly impact forecast.

        Returns:
            {
                "timeline": [
                    {"hour": 8, "hour_label": "08:00", "impact_score": 42, "risk_category": "Moderate"},
                    {"hour": 9, "hour_label": "09:00", "impact_score": 63, "risk_category": "High"},
                    ...
                ],
                "peak_hour": int,
                "peak_impact": float,
                "average_impact": float,
            }
        """
        timeline = []
        peak_impact = 0
        peak_hour = start_hour

        for offset in range(duration_hours):
            hour = (start_hour + offset) % 24

            prediction = self.impact_engine.compute_impact(
                event_cause=event_cause,
                corridor=corridor,
                day=day,
                hour=hour,
                police_station=police_station,
                event_type=event_type,
                priority=priority,
            )

            entry = {
                "hour": hour,
                "hour_label": f"{hour:02d}:00",
                "impact_score": prediction["impact_score"],
                "risk_category": prediction["risk_category"],
                "risk_color": prediction["risk_color"],
                "closure_probability": prediction["closure_probability"],
            }
            timeline.append(entry)

            if prediction["impact_score"] > peak_impact:
                peak_impact = prediction["impact_score"]
                peak_hour = hour

        avg_impact = round(
            sum(t["impact_score"] for t in timeline) / max(len(timeline), 1), 1
        )

        return {
            "timeline": timeline,
            "peak_hour": peak_hour,
            "peak_hour_label": f"{peak_hour:02d}:00",
            "peak_impact": peak_impact,
            "average_impact": avg_impact,
            "start_hour": start_hour,
            "duration_hours": duration_hours,
            "event_cause": event_cause,
            "corridor": corridor,
            "day": day,
        }
