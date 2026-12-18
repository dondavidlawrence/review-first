"""Turn each 20-second sensor window into the numbers a reviewer would scan first."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .simulate import HZ, NO_VEHICLE, T, Event

CLOSE_GAP_S = 2.0  # a simulation setting, not a standard: under 2 s behind counts as close

FEATURES = [
    "peak_g",
    "speed_at_brake_mph",
    "speed_drop_mph",
    "brake_duration_s",
    "speed_trend_before_mph_per_s",
    "over_limit_mph",
    "has_forward_sensor",
    "gap_10s_before_s",
    "gap_at_brake_s",
    "seconds_close_before",
    "gap_drop_last_3s_s",
    "collision_warning",
]

# The threshold baseline only gets these two.
BASIC_FEATURES = ["peak_g", "speed_at_brake_mph"]


def _brake_start_index(decel: np.ndarray) -> int:
    """First sample where braking passes 0.15 g in the run-up to the peak."""
    peak = int(np.argmax(decel))
    below = np.where(decel[:peak] < 0.15)[0]
    return int(below[-1] + 1) if below.size else peak


def event_features(ev: Event) -> dict:
    speed, decel, gap = ev.speed_mph, ev.decel_g, ev.headway_s
    b = _brake_start_index(decel)
    before = slice(0, b)
    five_s = max(b - 5 * HZ, 0)

    row = {
        "event_id": ev.event_id,
        "driver_id": ev.driver_id,
        "road": ev.road,
        "peak_g": float(decel.max()),
        "speed_at_brake_mph": float(speed[b]),
        "speed_drop_mph": float(speed[b] - speed[b:].min()),
        "brake_duration_s": float((decel > 0.15).sum() / HZ),
        "speed_trend_before_mph_per_s": float((speed[b] - speed[five_s]) / max((b - five_s) / HZ, 0.1)),
        "over_limit_mph": float(max(speed[: b + 1].max() - ev.posted_limit_mph, 0.0)),
        "has_forward_sensor": int(ev.has_forward_sensor),
    }

    if ev.has_forward_sensor and b > 0:
        ten_s = int(np.searchsorted(T, T[b] - 10.0))
        g_before = gap[before]
        row.update({
            "gap_10s_before_s": float(gap[ten_s]),
            "gap_at_brake_s": float(gap[b]),
            "seconds_close_before": float(np.nan_to_num(g_before, nan=NO_VEHICLE).__lt__(CLOSE_GAP_S).sum() / HZ),
            "gap_drop_last_3s_s": float(gap[max(b - 3 * HZ, 0)] - gap[b]),
            "collision_warning": int((np.nan_to_num(g_before[-3 * HZ:], nan=NO_VEHICLE) < 0.8).any()),
        })
    else:  # no forward sensor: the model has to work from speed and g-force alone
        row.update({k: np.nan for k in
                    ["gap_10s_before_s", "gap_at_brake_s", "seconds_close_before",
                     "gap_drop_last_3s_s", "collision_warning"]})
    return row


def build_table(events: list[Event]) -> pd.DataFrame:
    """One row per event. ``scenario`` and ``review_worthy`` are kept for grading only."""
    rows = []
    for ev in events:
        row = event_features(ev)
        row["scenario"] = ev.scenario
        row["review_worthy"] = int(ev.review_worthy)
        rows.append(row)
    df = pd.DataFrame(rows)
    return df.round(3)


def nothing_ahead(gap_s: float) -> bool:
    return bool(np.isfinite(gap_s) and gap_s >= NO_VEHICLE - 0.01)
