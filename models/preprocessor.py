"""
Traffic Forecasting Preprocessor and Model Engine
Bengaluru Traffic Police System
"""
import pandas as pd
import numpy as np
from datetime import datetime
import os
from math import radians, sin, cos, sqrt, atan2
from collections import defaultdict, deque

# ──────────────────────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────────────────────

EVENT_SEVERITY = {
    "accident": 9,
    "vip_movement": 8,
    "protest": 8,
    "procession": 7,
    "public_event": 7,
    "construction": 6,
    "congestion": 6,
    "tree_fall": 5,
    "water_logging": 5,
    "vehicle_breakdown": 4,
    "road_conditions": 4,
    "pot_holes": 3,
    "Debris": 3,
    "debris": 3,
    "Fog / Low Visibility": 4,
    "others": 3,
    "test_demo": 1,
}

CORRIDOR_PRIORITY = {
    "Tumkur Road": 9,
    "Bellary Road 1": 9,
    "Bellary Road 2": 8,
    "ORR East 1": 9,
    "ORR East 2": 8,
    "ORR West 1": 8,
    "ORR North 1": 8,
    "ORR North 2": 7,
    "CBD 1": 10,
    "CBD 2": 10,
    "Mysore Road": 8,
    "Bannerghata Road": 8,
    "Hosur Road": 8,
    "Magadi Road": 7,
    "Old Madras Road": 7,
    "West of Chord Road": 7,
    "IRR(Thanisandra road)": 6,
    "Non-corridor": 3,
}

# Adjacent corridors for ripple graph (manually defined + data-driven)
CORRIDOR_ADJACENCY = {
    "CBD 1": ["CBD 2", "Bellary Road 1", "Mysore Road"],
    "CBD 2": ["CBD 1", "Bellary Road 1", "ORR East 1"],
    "Bellary Road 1": ["Bellary Road 2", "CBD 1", "CBD 2", "ORR North 1"],
    "Bellary Road 2": ["Bellary Road 1", "ORR North 1", "ORR North 2"],
    "Tumkur Road": ["ORR North 2", "ORR West 1", "West of Chord Road"],
    "ORR North 1": ["ORR North 2", "Bellary Road 1", "Bellary Road 2"],
    "ORR North 2": ["ORR North 1", "Tumkur Road", "ORR East 2"],
    "ORR East 1": ["ORR East 2", "CBD 2", "Old Madras Road", "Hosur Road"],
    "ORR East 2": ["ORR East 1", "ORR North 2"],
    "ORR West 1": ["Tumkur Road", "Mysore Road", "West of Chord Road", "Magadi Road"],
    "Mysore Road": ["ORR West 1", "Magadi Road", "Bannerghata Road"],
    "Bannerghata Road": ["Mysore Road", "Hosur Road"],
    "Hosur Road": ["Bannerghata Road", "ORR East 1"],
    "Magadi Road": ["Mysore Road", "ORR West 1", "West of Chord Road"],
    "Old Madras Road": ["ORR East 1", "CBD 1"],
    "West of Chord Road": ["Tumkur Road", "Magadi Road", "ORR West 1"],
    "IRR(Thanisandra road)": ["ORR North 1", "Bellary Road 2"],
    "Non-corridor": [],
}

DIVERSION_ROUTES = {
    "CBD 1": "Use Palace Road → Millers Road → Jayamahal Road as diversion",
    "CBD 2": "Divert via MG Road → Residency Road → Richmond Road",
    "Bellary Road 1": "Use Jayamahal Road → Sadashivanagar as alternate",
    "Bellary Road 2": "Divert via Hebbal Flyover inner lane or Thanisandra Road",
    "Tumkur Road": "Use Chord Road → Yeshwanthpur as alternate corridor",
    "ORR North 1": "Divert traffic via MBT Road inner service lane",
    "ORR North 2": "Use Bhattarahalli Road or Kodigehalli Main Road",
    "ORR East 1": "Divert via Sarjapur Road → Carmelram Road",
    "ORR East 2": "Use Whitefield Main Road as alternate",
    "ORR West 1": "Divert via Kengeri Satellite Town → Nagarabhavi",
    "Mysore Road": "Use Chord Road → Vijayanagar as alternate",
    "Bannerghata Road": "Divert via JP Nagar → Gubbalala cross",
    "Hosur Road": "Use Bommanahalli inner roads → Electronic City Phase 2",
    "Magadi Road": "Divert via Chord Road → Rajajinagar",
    "Old Madras Road": "Use Suranjan Das Road → HAL Airport Road",
    "West of Chord Road": "Divert via Rajajinagar 1st Block main road",
    "IRR(Thanisandra road)": "Use Hennur Road → Banaswadi alternate",
    "Non-corridor": "Local diversion via nearest parallel road — coordinate with local PS",
}

# Peak hours in Bengaluru (higher risk multiplier)
PEAK_HOURS = {7, 8, 9, 17, 18, 19, 20}
NEAR_PEAK_HOURS = {6, 10, 16, 21}

# ──────────────────────────────────────────────────────────────
# Data Pipeline
# ──────────────────────────────────────────────────────────────

class TrafficDataEngine:
    """Central data processing and prediction engine."""

    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.df = None
        self.corridor_stats = {}
        self.junction_stats = {}
        self.heatmap_data = []
        self.hotspots = []
        self.hourly_distribution = {}
        self.daily_distribution = {}
        self.event_duration_stats = {}
        self.co_occurrence_weights = defaultdict(lambda: defaultdict(float))
        self._load_and_prepare()

    # ── 1. Load & Clean ─────────────────────────────────────────
    def _load_and_prepare(self):
        df = pd.read_csv(self.csv_path, low_memory=False)

        # Standardise event_cause casing
        df["event_cause"] = df["event_cause"].str.strip().str.lower().replace({
            "debris": "debris", "fog / low visibility": "fog_low_visibility"
        })

        # Parse datetime
        df["start_datetime"] = pd.to_datetime(df["start_datetime"], format="mixed", utc=True, errors="coerce")
        df["closed_datetime"] = pd.to_datetime(df["closed_datetime"], format="mixed", utc=True, errors="coerce")
        df["end_datetime"] = pd.to_datetime(df["end_datetime"], format="mixed", utc=True, errors="coerce")

        # Time features
        df["hour"] = df["start_datetime"].dt.hour
        df["day_of_week"] = df["start_datetime"].dt.day_name()
        df["weekday_num"] = df["start_datetime"].dt.dayofweek
        df["month"] = df["start_datetime"].dt.month_name()
        df["is_weekend"] = df["weekday_num"].isin([5, 6])
        df["is_peak"] = df["hour"].isin(PEAK_HOURS)
        df["is_near_peak"] = df["hour"].isin(NEAR_PEAK_HOURS)

        # Duration in minutes
        df["duration_min"] = (
            df["closed_datetime"] - df["start_datetime"]
        ).dt.total_seconds() / 60.0
        df["duration_min"] = df["duration_min"].clip(lower=0, upper=1440)  # cap at 24h

        # Corridor fill
        df["corridor"] = df["corridor"].fillna("Non-corridor").str.strip()
        df["priority_num"] = df["priority"].map({"High": 2, "Low": 1}).fillna(1)
        df["road_closure_num"] = df["requires_road_closure"].astype(int)

        # Filter Bengaluru bounding box
        df = df[
            (df["latitude"].between(12.7, 13.35)) &
            (df["longitude"].between(77.25, 77.85))
        ].copy()

        self.df = df
        self._compute_corridor_stats()
        self._compute_event_durations()
        self._compute_heatmap()
        self._compute_hotspots()
        self._compute_temporal_distributions()
        self._build_co_occurrence_graph()

    # ── 2. Corridor Statistics ───────────────────────────────────
    def _compute_corridor_stats(self):
        grp = self.df.groupby("corridor").agg(
            count=("id", "count"),
            road_closure_rate=("road_closure_num", "mean"),
            avg_priority=("priority_num", "mean"),
            avg_duration=("duration_min", "mean"),
        ).reset_index()

        for _, row in grp.iterrows():
            self.corridor_stats[row["corridor"]] = {
                "count": int(row["count"]),
                "road_closure_rate": round(float(row["road_closure_rate"]), 3),
                "avg_priority": round(float(row["avg_priority"]), 2),
                "avg_duration": round(float(row.get("avg_duration", 60)), 1) if not pd.isna(row.get("avg_duration", 0)) else 60.0,
                "risk_score": self._corridor_base_risk(row),
            }

    def _corridor_base_risk(self, row) -> float:
        corridor_name = row["corridor"]
        base = CORRIDOR_PRIORITY.get(corridor_name, 5)
        closure_w = row["road_closure_rate"] * 20
        count_w = min(row["count"] / 50, 10)
        return round(min(base + closure_w + count_w, 100) / 10, 2)

    # ── 3. Duration Statistics ───────────────────────────────────
    def _compute_event_durations(self):
        valid = self.df[self.df["duration_min"] > 0]
        grp = valid.groupby("event_cause")["duration_min"].agg(["mean", "median", "std"]).reset_index()
        for _, row in grp.iterrows():
            self.event_duration_stats[row["event_cause"]] = {
                "mean": round(float(row["mean"]), 1),
                "median": round(float(row["median"]), 1),
                "std": round(float(row.get("std", 30) or 30), 1),
            }

    # ── 4. Heatmap Data ─────────────────────────────────────────
    def _compute_heatmap(self):
        valid = self.df[["latitude", "longitude", "priority_num", "road_closure_num"]].dropna()
        records = []
        for _, row in valid.iterrows():
            weight = 0.5 + row["priority_num"] * 0.3 + row["road_closure_num"] * 0.2
            records.append([round(float(row["latitude"]), 5),
                            round(float(row["longitude"]), 5),
                            round(weight, 2)])
        self.heatmap_data = records

    # ── 5. Hotspots ──────────────────────────────────────────────
    def _compute_hotspots(self):
        """Cluster incidents by ~0.5km grid cells and rank top 30."""
        df = self.df.dropna(subset=["latitude", "longitude"]).copy()
        df["lat_bin"] = (df["latitude"] * 200).round() / 200
        df["lon_bin"] = (df["longitude"] * 200).round() / 200

        cluster = df.groupby(["lat_bin", "lon_bin"]).agg(
            count=("id", "count"),
            road_closure_rate=("road_closure_num", "mean"),
            avg_priority=("priority_num", "mean"),
            top_cause=("event_cause", lambda x: x.mode().iloc[0] if len(x) > 0 else "unknown"),
            top_corridor=("corridor", lambda x: x.mode().iloc[0] if len(x) > 0 else "Unknown"),
        ).reset_index()

        cluster["hotspot_score"] = (
            cluster["count"] * 1.0 +
            cluster["road_closure_rate"] * 20 +
            cluster["avg_priority"] * 5
        )
        cluster = cluster.sort_values("hotspot_score", ascending=False).head(30)

        for _, row in cluster.iterrows():
            score = row["hotspot_score"]
            if score >= 40:
                cat = "Black Spot"
                color = "#FF0000"
            elif score >= 20:
                cat = "Red Spot"
                color = "#FF6600"
            elif score >= 10:
                cat = "Amber Spot"
                color = "#FFC200"
            else:
                cat = "Green Spot"
                color = "#00C851"

            self.hotspots.append({
                "lat": float(row["lat_bin"]),
                "lon": float(row["lon_bin"]),
                "count": int(row["count"]),
                "road_closure_rate": round(float(row["road_closure_rate"]) * 100, 1),
                "top_cause": str(row["top_cause"]),
                "corridor": str(row["top_corridor"]),
                "hotspot_score": round(float(score), 1),
                "category": cat,
                "color": color,
            })

    # ── 6. Temporal Distributions ────────────────────────────────
    def _compute_temporal_distributions(self):
        hour_counts = self.df["hour"].value_counts().sort_index()
        self.hourly_distribution = {int(k): int(v) for k, v in hour_counts.items()}

        day_counts = self.df["day_of_week"].value_counts()
        self.daily_distribution = {str(k): int(v) for k, v in day_counts.items()}

        # 24x7 heatmap (hour × day_of_week)
        days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        pivot = pd.crosstab(self.df["hour"], self.df["day_of_week"])
        pivot = pivot.reindex(columns=[d for d in days_order if d in pivot.columns], fill_value=0)
        self.heatmap_grid = {
            "hours": list(range(24)),
            "days": days_order,
            "values": [[int(pivot.get(day, pd.Series()).get(h, 0)) for day in days_order] for h in range(24)],
        }

        # Event cause breakdown
        cause_counts = self.df["event_cause"].value_counts().head(12)
        self.event_cause_dist = {str(k): int(v) for k, v in cause_counts.items()}

        # Corridor incident counts
        corridor_counts = self.df[self.df["corridor"] != "Non-corridor"]["corridor"].value_counts().head(15)
        self.corridor_counts = {str(k): int(v) for k, v in corridor_counts.items()}

    # ── 7. Co-occurrence Graph ───────────────────────────────────
    def _build_co_occurrence_graph(self):
        """Find corridors that co-occur in the same 30-min window and weight them."""
        df = self.df[["start_datetime", "corridor"]].dropna().sort_values("start_datetime")
        window_min = 30

        for i, row in df.iterrows():
            t = row["start_datetime"]
            c = row["corridor"]
            if c == "Non-corridor":
                continue
            # Find all incidents within +30 min
            mask = (df["start_datetime"] >= t) & (df["start_datetime"] <= t + pd.Timedelta(minutes=window_min))
            concurrent = df[mask]["corridor"].unique()
            for other in concurrent:
                if other != c and other != "Non-corridor":
                    self.co_occurrence_weights[c][other] += 1

        # Normalise weights
        for c in self.co_occurrence_weights:
            total = sum(self.co_occurrence_weights[c].values())
            if total > 0:
                for other in self.co_occurrence_weights[c]:
                    self.co_occurrence_weights[c][other] /= total

    # ──────────────────────────────────────────────────────────────
    # Prediction API
    # ──────────────────────────────────────────────────────────────

    def predict(self, event_cause: str, corridor: str, day: str, hour: int,
                lat: float = None, lon: float = None) -> dict:
        """
        Core prediction: returns impact score, risk category, resources, diversion.
        """
        event_cause = event_cause.strip().lower()
        corridor = corridor.strip()

        # ── Impact Score ─────────────────────────────────────────
        severity = EVENT_SEVERITY.get(event_cause, 3) / 10.0          # 0–1
        corridor_risk = CORRIDOR_PRIORITY.get(corridor, 5) / 10.0      # 0–1

        hour_mult = 1.5 if hour in PEAK_HOURS else (1.2 if hour in NEAR_PEAK_HOURS else 1.0)
        weekend_mult = 0.85 if day in ("Saturday", "Sunday") else 1.0

        # Historical frequency at this location
        cs = self.corridor_stats.get(corridor, {})
        hist_closure = cs.get("road_closure_rate", 0.05)
        hist_count = cs.get("count", 10)
        freq_factor = min(hist_count / 500, 0.3)

        road_closure_prob = self._estimate_road_closure_prob(event_cause, corridor)

        raw_score = (
            severity * 35 +
            corridor_risk * 25 +
            road_closure_prob * 20 +
            freq_factor * 10 +
            (hour_mult - 1.0) * 10
        ) * weekend_mult

        impact_score = round(min(max(raw_score, 0), 100), 1)

        # ── Risk Category ────────────────────────────────────────
        if impact_score >= 72:
            risk_category = "Critical"
            risk_color = "#FF2D2D"
        elif impact_score >= 50:
            risk_category = "High"
            risk_color = "#FF8C00"
        elif impact_score >= 28:
            risk_category = "Moderate"
            risk_color = "#FFC200"
        else:
            risk_category = "Low"
            risk_color = "#00C851"

        # ── Resource Allocation ──────────────────────────────────
        officers = self._calc_officers(impact_score, event_cause)
        barricades = self._calc_barricades(impact_score, event_cause, road_closure_prob)

        # ── Diversion ────────────────────────────────────────────
        diversion = DIVERSION_ROUTES.get(corridor, "Coordinate with nearest police station for local diversion")

        # ── Normalisation Time ───────────────────────────────────
        norm_time = self.predict_normalisation_time(event_cause, corridor, hour, day)

        # ── Hotspot Category ─────────────────────────────────────
        if lat and lon:
            hotspot_cat = self._classify_hotspot(lat, lon)
        else:
            hotspot_cat = self._classify_hotspot_by_corridor(corridor)

        return {
            "impact_score": impact_score,
            "risk_category": risk_category,
            "risk_color": risk_color,
            "officers_required": officers,
            "barricades_required": barricades,
            "diversion_recommendation": diversion,
            "hotspot_category": hotspot_cat,
            "normalisation_time_min": norm_time,
            "road_closure_probability": round(road_closure_prob * 100, 1),
            "corridor": corridor,
            "event_cause": event_cause,
            "hour": hour,
            "day": day,
        }

    def _estimate_road_closure_prob(self, cause: str, corridor: str) -> float:
        """Estimate probability of road closure from historical data."""
        sub = self.df[
            (self.df["event_cause"] == cause) &
            (self.df["corridor"] == corridor)
        ]
        if len(sub) > 3:
            return float(sub["road_closure_num"].mean())
        # Fallback: cause-level
        sub2 = self.df[self.df["event_cause"] == cause]
        if len(sub2) > 0:
            return float(sub2["road_closure_num"].mean())
        return 0.05

    def _calc_officers(self, impact: float, cause: str) -> int:
        base = max(2, int(impact / 12))
        if cause in ("accident", "vip_movement", "protest", "procession", "public_event"):
            base = max(base, 4)
        if cause in ("vip_movement",):
            base = max(base, 8)
        return min(base, 15)

    def _calc_barricades(self, impact: float, cause: str, closure_prob: float) -> int:
        base = int(impact / 8)
        if closure_prob > 0.3:
            base += 5
        if cause in ("construction", "tree_fall", "accident"):
            base += 3
        if cause == "vip_movement":
            base += 8
        return min(max(base, 0), 25)

    def _classify_hotspot(self, lat: float, lon: float) -> str:
        """Find nearest hotspot within 1km and return its category."""
        best_dist = float("inf")
        best_cat = "Green Spot"
        for hs in self.hotspots:
            d = haversine(lat, lon, hs["lat"], hs["lon"])
            if d < best_dist:
                best_dist = d
                best_cat = hs["category"]
        if best_dist > 1.5:
            return "Unclassified"
        return best_cat

    def _classify_hotspot_by_corridor(self, corridor: str) -> str:
        cs = self.corridor_stats.get(corridor, {})
        risk = cs.get("risk_score", 3)
        if risk >= 8:
            return "Black Spot"
        elif risk >= 6:
            return "Red Spot"
        elif risk >= 4:
            return "Amber Spot"
        return "Green Spot"

    # ──────────────────────────────────────────────────────────────
    # Normalisation Time Prediction
    # ──────────────────────────────────────────────────────────────

    def predict_normalisation_time(self, cause: str, corridor: str, hour: int, day: str) -> dict:
        """Predict time to normalise traffic (minutes) with confidence band."""
        stats = self.event_duration_stats.get(cause, {"mean": 90, "median": 60, "std": 45})

        base = stats.get("median", 60)

        # Corridor multiplier
        cp = CORRIDOR_PRIORITY.get(corridor, 5)
        corridor_mult = 1.0 + (cp - 5) * 0.08  # CBD corridors ~40% longer

        # Time of day multiplier
        if hour in PEAK_HOURS:
            time_mult = 1.45
        elif hour in NEAR_PEAK_HOURS:
            time_mult = 1.2
        elif 0 <= hour <= 5:
            time_mult = 0.7
        else:
            time_mult = 1.0

        # Weekend reduction
        if day in ("Saturday", "Sunday"):
            time_mult *= 0.85

        estimate = round(base * corridor_mult * time_mult)
        std = stats.get("std", 30)
        lower = max(5, round(estimate - std * 0.5))
        upper = round(estimate + std * 0.5)

        # Human-readable
        def fmt(m):
            if m < 60:
                return f"{m} min"
            return f"{m // 60}h {m % 60}min"

        return {
            "estimate_min": estimate,
            "lower_bound_min": lower,
            "upper_bound_min": upper,
            "estimate_fmt": fmt(estimate),
            "range_fmt": f"{fmt(lower)} – {fmt(upper)}",
        }

    # ──────────────────────────────────────────────────────────────
    # Ripple Effect Engine
    # ──────────────────────────────────────────────────────────────

    def compute_ripple_effect(self, corridor: str, impact_score: float) -> list:
        """
        BFS from source corridor through adjacency graph.
        Each hop attenuates impact by 40%.
        Co-occurrence weights amplify certain corridors.
        Returns list of affected corridors with impact and ETA.
        """
        results = []
        visited = {corridor}
        queue = deque()

        # Seed with immediate neighbours
        neighbours = CORRIDOR_ADJACENCY.get(corridor, [])
        for nb in neighbours:
            co_w = self.co_occurrence_weights.get(corridor, {}).get(nb, 0.1)
            hop_impact = impact_score * 0.6 * (1 + co_w)
            queue.append((nb, round(hop_impact, 1), 1, 5))  # (corridor, impact, hop, delay_min)
            visited.add(nb)

        while queue:
            curr_corridor, curr_impact, hop, delay = queue.popleft()
            if curr_impact < 5 or hop > 3:
                continue

            cs = self.corridor_stats.get(curr_corridor, {})
            avg_dur = cs.get("avg_duration", 60)

            results.append({
                "corridor": curr_corridor,
                "impact": round(curr_impact, 1),
                "hop": hop,
                "delay_min": delay,
                "avg_normalisation_min": round(avg_dur),
                "risk": "High" if curr_impact >= 50 else ("Moderate" if curr_impact >= 25 else "Low"),
                "diversion": DIVERSION_ROUTES.get(curr_corridor, "Contact local PS"),
            })

            # Propagate further
            next_neighbours = CORRIDOR_ADJACENCY.get(curr_corridor, [])
            for nb in next_neighbours:
                if nb not in visited:
                    co_w = self.co_occurrence_weights.get(curr_corridor, {}).get(nb, 0.05)
                    next_impact = curr_impact * 0.5 * (1 + co_w)
                    next_delay = delay + 8 + hop * 3
                    queue.append((nb, round(next_impact, 1), hop + 1, next_delay))
                    visited.add(nb)

        # Sort by impact descending
        results.sort(key=lambda x: x["impact"], reverse=True)
        return results

    # ──────────────────────────────────────────────────────────────
    # Accessor Methods (for API endpoints)
    # ──────────────────────────────────────────────────────────────

    def get_heatmap_data(self) -> list:
        return self.heatmap_data

    def get_hotspots(self) -> list:
        return self.hotspots

    def get_corridors(self) -> list:
        return sorted([c for c in self.corridor_stats.keys() if c != "Non-corridor"])

    def get_timeline_data(self) -> dict:
        return {
            "hourly": self.hourly_distribution,
            "daily": self.daily_distribution,
            "heatmap_grid": self.heatmap_grid,
            "event_cause_dist": self.event_cause_dist,
            "corridor_counts": self.corridor_counts,
        }

    def get_corridor_risk_table(self) -> list:
        rows = []
        for name, stats in self.corridor_stats.items():
            if name == "Non-corridor":
                continue
            rows.append({
                "corridor": name,
                "incident_count": stats["count"],
                "road_closure_rate_pct": round(stats["road_closure_rate"] * 100, 1),
                "avg_duration_min": stats["avg_duration"],
                "risk_score": stats["risk_score"],
            })
        rows.sort(key=lambda x: x["risk_score"], reverse=True)
        return rows

    def get_summary_stats(self) -> dict:
        total = len(self.df)
        active = int((self.df["status"] == "active").sum())
        high_priority = int((self.df["priority"] == "High").sum())
        road_closures = int(self.df["road_closure_num"].sum())
        return {
            "total_incidents": total,
            "active_incidents": active,
            "high_priority_pct": round(high_priority / total * 100, 1),
            "road_closures": road_closures,
            "road_closure_rate_pct": round(road_closures / total * 100, 1),
            "total_corridors": len([c for c in self.corridor_stats if c != "Non-corridor"]),
            "total_hotspots": len(self.hotspots),
        }


# ──────────────────────────────────────────────────────────────
# Utility
# ──────────────────────────────────────────────────────────────

def haversine(lat1, lon1, lat2, lon2) -> float:
    """Distance in km between two lat/lon points."""
    R = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return R * 2 * atan2(sqrt(a), sqrt(1 - a))
