"""Plain-word reasons shown next to each event in the queue.

Reasons describe what the sensors recorded. They never say who was at fault;
that is what the video and the reviewer are for.
"""

from __future__ import annotations

import math

import pandas as pd

from .features import CLOSE_GAP_S


def reasons(row: pd.Series) -> str:
    out = [f"Braking {row.peak_g:.2f} g from {row.speed_at_brake_mph:.0f} mph"]
    if row.brake_duration_s < 0.4 and row.speed_drop_mph < 3:
        out.append("Short jolt with almost no speed change (check for a pothole or bump)")
    if row.over_limit_mph >= 5:
        out.append(f"{row.over_limit_mph:.0f} mph over the posted limit before braking")
    if row.speed_trend_before_mph_per_s <= -0.4:
        out.append("Was already slowing before the hard stop")
    if not row.has_forward_sensor:
        out.append("No forward sensor on this truck: speed and g-force only")
    elif not math.isnan(row.seconds_close_before):
        if row.seconds_close_before >= 5:
            out.append(f"Under {CLOSE_GAP_S:.0f} s behind the vehicle ahead for "
                       f"{row.seconds_close_before:.0f} s before braking")
        if row.gap_drop_last_3s_s >= 1.5:
            out.append("Gap ahead shrank suddenly just before braking "
                       "(seen when a vehicle moves in; confirm on video)")
        if row.collision_warning:
            out.append("Forward collision warning before braking")
    return "; ".join(out)
