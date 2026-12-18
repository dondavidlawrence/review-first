"""Simulated dashcam braking events. No real or company data is used anywhere.

Each event is a 20-second sensor window (15 s before the trigger, 5 s after),
sampled at 10 Hz, like the clip a dashcam saves when it detects hard braking:

  speed_mph   vehicle speed
  decel_g     braking force in g (positive = slowing down)
  headway_s   time gap to the vehicle ahead, from a forward camera or radar.
              10.0 means nothing within range. NaN for the whole window means
              the truck has no forward sensor.

Every event also carries what the video showed (``scenario``) and what a
reviewer decided after watching it (``review_worthy``). The model never sees
either: they exist only to grade the queue afterwards.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

HZ = 10
T = np.round(np.arange(-15.0, 5.0, 1 / HZ), 1)  # seconds relative to the trigger
G_TO_MPH_PER_S = 21.94  # 1 g = 9.81 m/s^2 = 21.94 mph per second
NO_VEHICLE = 10.0
DEVICE_TRIGGER_G = 0.30  # the dashcam saves a clip when braking passes this

# What the video showed, how often it happens, and how often a reviewer who
# watched it wanted a conversation with the driver.
SCENARIOS = {
    #  name                  share  chance reviewer flags it
    "normal_stop":          (0.33, 0.05),
    "cut_in":               (0.15, 0.10),
    "following_too_close":  (0.15, 0.95),
    "late_braking":         (0.08, 0.90),
    "too_fast":             (0.10, 0.85),
    "road_hazard":          (0.07, 0.15),
    "pothole_or_bump":      (0.12, 0.00),
}

SCENARIO_LABELS = {
    "normal_stop": "Normal stop (light or traffic)",
    "cut_in": "Avoided a cut-in",
    "following_too_close": "Following too closely",
    "late_braking": "Late braking (closing on slower traffic)",
    "too_fast": "Too fast for the road",
    "road_hazard": "Animal or debris in the road",
    "pothole_or_bump": "Pothole or sensor bump",
}

ROADS = [("highway", 65, 0.55), ("arterial", 45, 0.30), ("city", 35, 0.15)]


@dataclass
class Event:
    event_id: str
    driver_id: str
    scenario: str
    review_worthy: bool
    road: str
    posted_limit_mph: int   # from map data, so occasionally wrong
    has_forward_sensor: bool
    speed_mph: np.ndarray
    decel_g: np.ndarray
    headway_s: np.ndarray


def _brake_pulse(peak_g: float, center: float, width: float) -> np.ndarray:
    """A smooth braking pulse that peaks at ``peak_g``."""
    x = (T - center) / width
    pulse = np.where(np.abs(x) < 0.5, np.cos(np.pi * x) ** 2, 0.0)
    return peak_g * pulse


def _speed_from_decel(v0: float, decel: np.ndarray, pre_slope: float = 0.0) -> np.ndarray:
    """Integrate braking (and any gentle slowing before it) into a speed trace."""
    dv = (decel * G_TO_MPH_PER_S + pre_slope) / HZ
    return np.clip(v0 - np.cumsum(dv), 0.0, None)


def make_trace(scenario: str, rng: np.random.Generator, *, peak_g: float | None = None,
               v0: float | None = None, limit: int = 65,
               has_sensor: bool = True,
               close_gap: float | None = None, dropouts: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build (speed_mph, decel_g, headway_s) for one event of the given scenario."""
    noise = rng.normal(0, 0.012, T.size)
    speed_noise = rng.normal(0, 0.15, T.size)
    headway = np.full(T.size, NO_VEHICLE)
    pre_slope = 0.0
    width = rng.uniform(1.8, 3.0)
    center = 0.6

    if scenario == "normal_stop":
        v0 = v0 or rng.uniform(limit - 30, limit - 2)
        peak_g = peak_g or float(np.clip(rng.normal(0.37, 0.06), 0.30, 0.62))
        pre_slope = rng.uniform(0.25, 0.6)          # already easing off
        if rng.random() < 0.3:   # stop-and-go traffic: close gaps are normal here
            headway[:] = rng.uniform(1.3, 2.4)
        else:
            headway[:] = rng.uniform(3.0, 5.0)
        headway -= np.clip((T + 8) * 0.05, 0, None)  # lead vehicle slowing ahead
    elif scenario == "cut_in":
        v0 = v0 or rng.uniform(limit - 8, limit + 3)
        peak_g = peak_g or rng.uniform(0.40, 0.70)
        gap_before = rng.uniform(2.5, 5.5)
        t_cut = rng.uniform(-2.2, -1.2)
        gap_after = rng.uniform(0.6, 1.6)
        headway[:] = gap_before + rng.normal(0, 0.08, T.size)
        after = T >= t_cut
        headway[after] = gap_after + np.clip(T[after] - center, 0, None) * 0.5
    elif scenario == "following_too_close":
        v0 = v0 or rng.uniform(limit - 8, limit + 4)
        peak_g = peak_g or rng.uniform(0.32, 0.66)
        gap = close_gap or rng.uniform(0.9, 2.6)
        headway[:] = gap + rng.normal(0, 0.06, T.size)
        brake = T >= -1.0
        headway[brake] = np.clip(gap - 0.4, 0.4, None) + np.clip(T[brake] - center, 0, None) * 0.4
    elif scenario == "late_braking":
        v0 = v0 or rng.uniform(limit - 6, limit + 4)
        peak_g = peak_g or rng.uniform(0.44, 0.78)
        start = rng.uniform(3.5, 5.0)
        headway[:] = np.clip(start - (T + 15) * (start - 0.45) / 14.0, 0.4, None)
        width = rng.uniform(1.4, 2.2)
    elif scenario == "too_fast":
        over = rng.uniform(6, 18)
        v0 = v0 or limit + over
        peak_g = peak_g or rng.uniform(0.32, 0.62)
        headway[:] = rng.uniform(2.5, 4.5)
    elif scenario == "road_hazard":
        v0 = v0 or rng.uniform(limit - 10, limit + 2)
        peak_g = peak_g or rng.uniform(0.45, 0.82)
        width = rng.uniform(1.2, 2.0)
    elif scenario == "pothole_or_bump":
        v0 = v0 or rng.uniform(limit - 15, limit + 2)
        peak_g = peak_g or rng.uniform(0.40, 1.0)
        width = rng.uniform(0.15, 0.3)
        if rng.random() < 0.5:
            headway[:] = rng.uniform(3.0, 5.0)
    else:
        raise ValueError(f"unknown scenario {scenario!r}")

    decel = _brake_pulse(peak_g, center, width)
    if scenario == "pothole_or_bump":
        speed = np.full(T.size, float(v0)) - np.clip(T + 15, 0, None) * 0.02
        decel = decel - 0.6 * _brake_pulse(peak_g, center + width, width)  # jolt rebounds
    else:
        pre = np.where(T < center - width / 2, pre_slope, 0.0)
        speed = _speed_from_decel(float(v0), decel, 0.0)
        speed = np.clip(speed - np.cumsum(pre) / HZ, 0, None)
    speed = speed + speed_noise
    decel = decel + noise
    headway = np.clip(headway, 0.2, NO_VEHICLE)
    if not has_sensor:
        headway = np.full(T.size, np.nan)
    elif dropouts and rng.random() < 0.12:   # the forward sensor loses the target for a few seconds
        start = rng.integers(0, T.size - 50)
        headway[start:start + rng.integers(20, 50)] = np.nan
    return np.round(speed, 2), np.round(decel, 3), np.round(headway, 2)


def simulate_events(n_events: int = 5000, n_drivers: int = 140, seed: int = 7) -> list[Event]:
    """Simulate a fleet's worth of hard-braking events."""
    rng = np.random.default_rng(seed)
    drivers = [f"D{i:03d}" for i in range(n_drivers)]
    # About three in four trucks have a forward camera or radar.
    sensor = {d: bool(rng.random() < 0.75) for d in drivers}
    names = list(SCENARIOS)
    shares = np.array([SCENARIOS[s][0] for s in names])
    shares = shares / shares.sum()
    road_p = np.array([r[2] for r in ROADS])

    events = []
    for i in range(n_events):
        driver = drivers[rng.integers(n_drivers)]
        scenario = names[rng.choice(len(names), p=shares)]
        road, limit, _ = ROADS[rng.choice(len(ROADS), p=road_p)]
        speed, decel, headway = make_trace(scenario, rng, limit=limit, has_sensor=sensor[driver])
        worthy = bool(rng.random() < SCENARIOS[scenario][1])
        # Map speed-limit data is wrong now and then (stale or the wrong road).
        map_limit = limit + int(rng.choice([-10, 10])) if rng.random() < 0.15 else limit
        events.append(Event(f"E{i:05d}", driver, scenario, worthy, road, map_limit,
                            sensor[driver], speed, decel, headway))
    return events


def featured_pair(has_sensor: bool = True) -> list[Event]:
    """Two hard-braking events with the same g-force and the same speed.

    Event A: a car cut in and the driver braked to avoid it.
    Event B: the driver had been following too closely and had to brake.
    """
    pair = []
    for event_id, scenario, worthy in [("A", "cut_in", False),
                                       ("B", "following_too_close", True)]:
        rng = np.random.default_rng(11)  # same seed: same braking pulse and sensor noise
        speed, decel, headway = make_trace(scenario, rng, peak_g=0.52, v0=55.0, limit=65,
                                           has_sensor=has_sensor, close_gap=1.2,
                                           dropouts=False)
        pair.append(Event(f"Event {event_id}", "demo", scenario, worthy, "highway", 65,
                          has_sensor, speed, decel, headway))
    return pair
