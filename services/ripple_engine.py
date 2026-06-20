"""
Ripple Engine — Extended Ripple Effect with Zone Classification
Bengaluru Traffic Police — EventWise

Wraps TrafficDataEngine.compute_ripple_effect() with:
- Primary/Secondary/Tertiary zone classification
- Live congestion context amplification
- Spillover risk scoring
"""


class RippleEngine:
    """Extended ripple effect analysis with zone classification."""

    def __init__(self, traffic_engine):
        self.engine = traffic_engine

    def compute_extended_ripple(
        self,
        corridor: str,
        impact_score: float,
        live_context: dict = None,
    ) -> dict:
        """
        Compute ripple effect with zone classification.

        Returns:
            {
                "source_corridor": str,
                "impact_score": float,
                "affected_corridors": list,
                "total_affected": int,
                "zones": { "primary": [...], "secondary": [...], "tertiary": [...] },
                "spillover_risk_score": float,
                "affected_clusters": list,
            }
        """
        # Get base ripple from existing engine
        affected = self.engine.compute_ripple_effect(corridor, impact_score)

        # Apply live congestion amplification if available
        if live_context and live_context.get("congestion_index", 0) > 60:
            amp = 1.0 + (live_context["congestion_index"] - 60) / 200.0
            for a in affected:
                a["impact"] = round(min(a["impact"] * amp, 100), 1)
                if a["impact"] >= 50:
                    a["risk"] = "High"
                elif a["impact"] >= 25:
                    a["risk"] = "Moderate"
                else:
                    a["risk"] = "Low"

        # Zone classification
        primary = [a for a in affected if a["hop"] == 1 and a["impact"] > 30]
        secondary = [a for a in affected if a["hop"] == 2 and a["impact"] > 15]
        tertiary = [a for a in affected if a["hop"] >= 3 and a["impact"] > 5]

        # Spillover risk score (0-100)
        if affected:
            total_impact = sum(a["impact"] for a in affected)
            avg_impact = total_impact / len(affected)
            spillover_risk = round(min(avg_impact * len(affected) / 5, 100), 1)
        else:
            spillover_risk = 0

        # Affected clusters (unique corridors)
        affected_clusters = list(set(a["corridor"] for a in affected))

        return {
            "source_corridor": corridor,
            "impact_score": impact_score,
            "affected_corridors": affected,
            "total_affected": len(affected),
            "zones": {
                "primary": [{
                    "corridor": a["corridor"],
                    "impact": a["impact"],
                    "delay_min": a["delay_min"],
                } for a in primary],
                "secondary": [{
                    "corridor": a["corridor"],
                    "impact": a["impact"],
                    "delay_min": a["delay_min"],
                } for a in secondary],
                "tertiary": [{
                    "corridor": a["corridor"],
                    "impact": a["impact"],
                    "delay_min": a["delay_min"],
                } for a in tertiary],
            },
            "zone_summary": {
                "primary_count": len(primary),
                "secondary_count": len(secondary),
                "tertiary_count": len(tertiary),
            },
            "spillover_risk_score": spillover_risk,
            "affected_clusters": affected_clusters,
            "live_amplified": live_context is not None and live_context.get("congestion_index", 0) > 60,
        }
