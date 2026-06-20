"""
Resource Engine — Deployment Recommendation Generator
Bengaluru Traffic Police — EventWise

Generates deterministic, explainable resource deployment recommendations
with Resource Cost Score (Deployment Cost Index) per design feedback.
"""


class ResourceEngine:
    """Generates explainable resource deployment recommendations."""

    def recommend(
        self,
        impact_score: float,
        closure_probability: float,
        event_cause: str,
        priority: str = "High",
        event_type: str = "unplanned",
        live_context: dict = None,
        ripple_count: int = 0,
    ) -> dict:
        """
        Generate resource recommendations with cost scoring.

        Returns:
            {
                "officers": int,
                "barricades": int,
                "diversion_teams": int,
                "emergency_teams": int,
                "resource_cost_index": int (0-100),
                "resource_cost_label": str,
                "recommendations": list of explainable items
            }
        """
        event_cause = event_cause.strip().lower()

        # ── Officers ──────────────────────────────────────────────
        officers_base = max(2, int(impact_score / 10))
        officers_reason = [f"Base: {officers_base} (impact {impact_score}/10)"]

        # Event type modifiers
        if event_cause in ("vip_movement",):
            officers_base = max(officers_base, 10)
            officers_reason.append("+VIP movement requires minimum 10 officers")
        elif event_cause in ("protest", "public_event", "procession"):
            officers_base = max(officers_base, 6)
            officers_reason.append(f"+{event_cause.replace('_',' ').title()} requires minimum 6 officers")
        elif event_cause == "accident":
            officers_base = max(officers_base, 4)
            officers_reason.append("+Accident requires minimum 4 officers")

        # Priority modifier
        if priority == "High":
            officers_base = int(officers_base * 1.2)
            officers_reason.append("+20% for High priority")

        # Live congestion amplifier
        if live_context and live_context.get("congestion_index", 0) > 70:
            officers_base = int(officers_base * 1.15)
            officers_reason.append("+15% for heavy live congestion")

        officers = min(max(officers_base, 2), 30)

        # ── Barricades ────────────────────────────────────────────
        barricades_base = max(0, int(impact_score / 8))
        barricades_reason = [f"Base: {barricades_base} (impact/8)"]

        if closure_probability > 50:
            barricades_base += 6
            barricades_reason.append("+6 for high closure probability (>50%)")
        elif closure_probability > 30:
            barricades_base += 3
            barricades_reason.append("+3 for moderate closure probability (>30%)")

        if event_cause in ("construction", "tree_fall", "accident"):
            barricades_base += 4
            barricades_reason.append(f"+4 for {event_cause.replace('_',' ')}")
        if event_cause == "vip_movement":
            barricades_base += 8
            barricades_reason.append("+8 for VIP movement cordon")

        barricades = min(max(barricades_base, 0), 30)

        # ── Diversion Teams ───────────────────────────────────────
        diversion_teams = max(1, ripple_count // 2) if impact_score > 30 else 0
        diversion_reason = (
            f"{diversion_teams} teams for {ripple_count} affected corridors"
            if diversion_teams > 0 else "No diversion needed (low impact)"
        )

        # ── Emergency Teams ───────────────────────────────────────
        if impact_score > 90:
            emergency_teams = 2
            emergency_reason = "2 emergency teams — Critical+ impact"
        elif impact_score > 70:
            emergency_teams = 1
            emergency_reason = "1 emergency team — High impact"
        else:
            emergency_teams = 0
            emergency_reason = "No emergency team required"

        # ── Resource Cost Index ───────────────────────────────────
        # Weighted cost based on resource deployment
        officer_cost = officers * 2.5      # Each officer = 2.5 cost units
        barricade_cost = barricades * 1.5  # Each barricade = 1.5 cost units
        diversion_cost = diversion_teams * 8  # Each team = 8 cost units
        emergency_cost = emergency_teams * 15  # Each team = 15 cost units

        total_cost = officer_cost + barricade_cost + diversion_cost + emergency_cost
        max_possible = 30 * 2.5 + 30 * 1.5 + 5 * 8 + 2 * 15  # = 75 + 45 + 40 + 30 = 190
        cost_index = round(min(total_cost / max_possible * 100, 100), 1)

        if cost_index >= 75:
            cost_label = "Critical"
        elif cost_index >= 50:
            cost_label = "High"
        elif cost_index >= 25:
            cost_label = "Medium"
        else:
            cost_label = "Low"

        return {
            "officers": officers,
            "officers_reason": officers_reason,
            "barricades": barricades,
            "barricades_reason": barricades_reason,
            "diversion_teams": diversion_teams,
            "diversion_reason": diversion_reason,
            "emergency_teams": emergency_teams,
            "emergency_reason": emergency_reason,
            "resource_cost_index": cost_index,
            "resource_cost_label": cost_label,
            "total_cost_units": round(total_cost, 1),
            "cost_breakdown": {
                "officers": round(officer_cost, 1),
                "barricades": round(barricade_cost, 1),
                "diversion_teams": round(diversion_cost, 1),
                "emergency_teams": round(emergency_cost, 1),
            },
        }
