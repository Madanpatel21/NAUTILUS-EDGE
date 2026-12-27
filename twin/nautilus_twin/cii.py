"""Fuel / CO2 / Carbon Intensity Indicator (CII) advisory estimator.

Attained CII (IMO, MEPC.354(78) framework):
    CII = (annual CO2 [g]) / (capacity [dwt] * distance travelled [nm])   [gCO2/(dwt·nm)]
CO2 factors (tCO2/t fuel, IMO GHG study defaults): HFO 3.114, MDO/MGO 3.206, LNG 2.750.

Rating bands (A–E) depend on ship type, size segment and year (reference lines
and reduction factors are tabulated in regulation) — this module therefore
returns an *unrated* attained-CII value unless the caller supplies explicit
thresholds for the vessel's segment. Do not present indicative bands as
regulatory ratings. All outputs are ESTIMATES from reported/simulated fuel
and distance — advisory reporting support only.
"""
from __future__ import annotations

CO2_FACTOR = {"HFO": 3.114, "MDO": 3.206, "MGO": 3.206, "LNG": 2.750, "LPG": 3.000}

def co2_tonnes(fuel_tonnes: float, fuel_type: str = "MDO") -> float:
    if fuel_type not in CO2_FACTOR:
        raise ValueError(f"unknown fuel type {fuel_type!r}; known: {sorted(CO2_FACTOR)}")
    return float(fuel_tonnes) * CO2_FACTOR[fuel_type]

def attained_cii(fuel_tonnes: float, distance_nm: float, capacity_dwt: float, fuel_type: str = "MDO") -> float:
    """gCO2/(dwt·nm). Raises on non-positive capacity/distance."""
    if capacity_dwt <= 0 or distance_nm <= 0:
        raise ValueError("capacity and distance must be positive")
    co2_g = co2_tonnes(fuel_tonnes, fuel_type) * 1e6
    return co2_g / (capacity_dwt * distance_nm)

def cii_rating(value: float, thresholds: dict | None = None) -> str:
    """Letter rating ONLY if caller supplies segment thresholds {A,B,C,D} upper bounds.
    Without them returns 'unrated' — regulatory bands vary by ship type/size/year."""
    if not thresholds:
        return "unrated (supply vessel segment CII reference values)"
    for letter in ("A", "B", "C", "D"):
        if letter in thresholds and value <= thresholds[letter]:
            return letter
    return "E"

def voyage_summary(segments, capacity_dwt: float, fuel_type: str = "MDO", thresholds: dict | None = None) -> dict:
    """segments: [{hours, fuel_tonnes, distance_nm, avg_speed_kn?}, ...]
    Returns totals + attained CII (distance-weighted by construction) + estimates."""
    total_fuel = sum(float(s["fuel_tonnes"]) for s in segments)
    total_dist = sum(float(s["distance_nm"]) for s in segments)
    total_hours = sum(float(s.get("hours", 0.0)) for s in segments)
    co2 = co2_tonnes(total_fuel, fuel_type)
    cii = attained_cii(total_fuel, total_dist, capacity_dwt, fuel_type) if total_dist > 0 else None
    return {
        "segments": len(segments),
        "total_fuel_tonnes": round(total_fuel, 3),
        "total_co2_tonnes": round(co2, 3),
        "total_distance_nm": round(total_dist, 1),
        "total_hours": round(total_hours, 1),
        "attained_cii_g_per_dwt_nm": (round(cii, 4) if cii is not None else None),
        "cii_rating": cii_rating(cii, thresholds) if cii is not None else "n/a (no distance)",
        "fuel_type": fuel_type,
        "label": "estimated (advisory; verify fuel/distance logs and segment reference values)",
    }

def segment_from_engine_log(hours: float, fuel_lph: float, avg_speed_kn: float, fuel_density_t_per_l: float = 0.840) -> dict:
    """Convert a physics-engine log slice (hours × L/h) into a voyage segment."""
    fuel_t = hours * fuel_lph * fuel_density_t_per_l / 1000.0
    return {"hours": float(hours), "fuel_tonnes": fuel_t,
            "distance_nm": float(hours) * float(avg_speed_kn), "avg_speed_kn": float(avg_speed_kn)}
