"""Transparent statistical helpers; these methods do not support clinical decisions."""

from dataclasses import asdict, dataclass
from statistics import median


@dataclass(frozen=True)
class SignalConfig:
    minimum_sample_size: int = 30
    minimum_years: int = 4
    minimum_absolute_change: float = 15.0
    algorithm_version: str = "robust-change-v1"


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float] | None:
    if total <= 0 or successes < 0 or successes > total:
        return None
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5) / denominator
    return ((center - margin) * 100, (center + margin) * 100)


def year_over_year(values: list[dict]) -> list[dict]:
    ordered = sorted(values, key=lambda row: row["year"])
    result = []
    previous = None
    previous_year = None
    for row in ordered:
        value = row.get("resistance_percentage")
        result.append({
            "year": row["year"],
            "resistance_percentage": value,
            "change_pp": None if value is None or previous is None else round(value - previous, 1),
            "previous_year": previous_year if value is not None else None,
            "tested_count": row.get("tested_count"),
        })
        if value is not None:
            previous, previous_year = value, row["year"]
    return result


def assess_signal(rows: list[dict], config: SignalConfig | None = None) -> dict:
    """Flag a large final-year step only with adequate counts and a baseline history."""
    cfg = config or SignalConfig()
    valid = sorted(
        [r for r in rows if r.get("resistance_percentage") is not None],
        key=lambda row: row["year"],
    )
    if len(valid) < cfg.minimum_years:
        return {"eligible": False, "reason": "Insufficient data for reliable trend assessment.", "config": asdict(cfg)}
    recent = valid[-1]
    baseline = valid[:-1]
    if recent.get("tested_count") is None or recent["tested_count"] < cfg.minimum_sample_size:
        return {"eligible": False, "reason": "The latest observation is below the configured sample-size threshold.", "config": asdict(cfg)}
    baseline_values = [r["resistance_percentage"] for r in baseline]
    center = median(baseline_values)
    deviations = [abs(value - center) for value in baseline_values]
    mad = median(deviations)
    change = recent["resistance_percentage"] - baseline[-1]["resistance_percentage"]
    robust_deviation = 0 if mad == 0 and recent["resistance_percentage"] == center else (float("inf") if mad == 0 else abs(recent["resistance_percentage"] - center) / (1.4826 * mad))
    flagged = abs(change) >= cfg.minimum_absolute_change and robust_deviation >= 2
    return {
        "eligible": True,
        "flagged": flagged,
        "direction": "increase" if change > 0 else "decrease",
        "latest_year": recent["year"],
        "latest_value": recent["resistance_percentage"],
        "baseline_median": round(center, 1),
        "baseline_years": [r["year"] for r in baseline],
        "change_pp": round(change, 1),
        "robust_deviation": None if robust_deviation == float("inf") else round(robust_deviation, 2),
        "tested_count": recent.get("tested_count"),
        "method": "Final-year step versus prior median; absolute change threshold plus MAD-scaled deviation.",
        "reason": "Candidate signal for research review." if flagged else "No configured threshold exceeded.",
        "follow_up": "Review source continuity, susceptibility testing methods, case mix, and sample counts with domain experts.",
        "config": asdict(cfg),
    }
