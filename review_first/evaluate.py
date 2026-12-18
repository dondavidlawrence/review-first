"""Compare the threshold and the model at the same reviewer workload."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from .explain import reasons
from .features import build_table
from .rank import THRESHOLD_G, model_scores, threshold_flags, top_n_flags, train_model
from .simulate import SCENARIO_LABELS, featured_pair, simulate_events

FIRST, LATER = "Review First", "Review Later"


@dataclass
class Results:
    test: pd.DataFrame          # held-out events with flags, scores and reasons
    summary: pd.DataFrame       # one row per method
    misses: pd.DataFrame        # review-worthy events each method left in Review Later
    extra: pd.DataFrame         # events each method put first that the reviewer cleared
    by_sensor: pd.DataFrame     # how each method does with and without a forward sensor
    pair: pd.DataFrame          # the two featured same-g-force events
    n_train: int


def _summary(df: pd.DataFrame, col: str, name: str) -> dict:
    flagged = df[col] == 1
    worthy = df["review_worthy"] == 1
    return {
        "method": name,
        "Review First": int(flagged.sum()),
        "reviewer-flagged events caught": int((flagged & worthy).sum()),
        "reviewer-flagged events missed": int((~flagged & worthy).sum()),
        "share of reviewer-flagged events caught": f"{(flagged & worthy).sum() / worthy.sum():.0%}",
        "share of Review First the reviewer flagged": f"{(flagged & worthy).sum() / flagged.sum():.0%}",
    }


def run(n_events: int = 5000, seed: int = 7) -> Results:
    df = build_table(simulate_events(n_events=n_events, seed=seed))

    # Split by driver, so the model is graded on drivers it never trained on.
    split = GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=seed)
    train_idx, test_idx = next(split.split(df, groups=df["driver_id"]))
    train, test = df.iloc[train_idx].copy(), df.iloc[test_idx].copy()

    model = train_model(train, seed=seed)
    test["threshold_first"] = threshold_flags(test)
    test["model_score"] = model_scores(model, test).round(3)
    # Same workload: the model fills exactly as many Review First slots as the threshold.
    test["model_first"] = top_n_flags(test["model_score"].to_numpy(), int(test["threshold_first"].sum()))
    test["what_video_showed"] = test["scenario"].map(SCENARIO_LABELS)
    test["reasons"] = test.apply(reasons, axis=1)

    summary = pd.DataFrame([_summary(test, "threshold_first", f"Threshold (peak g >= {THRESHOLD_G:.2f})"),
                            _summary(test, "model_first", "Model (same workload)")])

    worthy = test[test["review_worthy"] == 1]
    misses = (worthy.assign(threshold_missed=1 - worthy["threshold_first"],
                            model_missed=1 - worthy["model_first"],
                            both_missed=(1 - worthy["threshold_first"]) * (1 - worthy["model_first"]))
              .groupby("what_video_showed")[["review_worthy", "threshold_missed", "model_missed", "both_missed"]]
              .sum().rename(columns={"review_worthy": "reviewer flagged"})
              .sort_values("threshold_missed", ascending=False))

    cleared = test[test["review_worthy"] == 0]
    extra = (cleared.groupby("what_video_showed")[["threshold_first", "model_first"]].sum()
             .rename(columns={"threshold_first": "threshold put first", "model_first": "model put first"})
             .sort_values("threshold put first", ascending=False))

    rows = []
    for has_sensor, part in test.groupby("has_forward_sensor"):
        w = part["review_worthy"] == 1
        rows.append({
            "forward sensor": "Yes" if has_sensor else "No",
            "events": len(part),
            "reviewer flagged": int(w.sum()),
            "threshold caught": f"{(part.loc[w, 'threshold_first'] == 1).mean():.0%}",
            "model caught": f"{(part.loc[w, 'model_first'] == 1).mean():.0%}",
            "model Review First the reviewer flagged":
                f"{part.loc[part['model_first'] == 1, 'review_worthy'].mean():.0%}",
        })
    by_sensor = pd.DataFrame(rows)

    # The featured pair, with and without a forward sensor.
    cutoff = float(test.loc[test["model_first"] == 1, "model_score"].min())
    pair_rows = []
    for has_sensor in (True, False):
        p = build_table(featured_pair(has_sensor=has_sensor))
        p["model_score"] = model_scores(model, p).round(3)
        for _, r in p.iterrows():
            pair_rows.append({
                "event": r.event_id,
                "what the video shows": SCENARIO_LABELS[r.scenario],
                "forward sensor": "Yes" if has_sensor else "No",
                "peak g": f"{r.peak_g:.2f}",
                "speed (mph)": f"{r.speed_at_brake_mph:.0f}",
                "threshold": FIRST if r.peak_g >= THRESHOLD_G else LATER,
                "model score": r.model_score,
                "model": FIRST if r.model_score >= cutoff else LATER,
                "reasons shown to the reviewer": reasons(r),
            })
    pair = pd.DataFrame(pair_rows)
    return Results(test, summary, misses, extra, by_sensor, pair, len(train))


def review_queue(res: Results) -> pd.DataFrame:
    """The queue a reviewer works from. The decision column is left blank on purpose."""
    q = res.test.sort_values("model_score", ascending=False)
    return pd.DataFrame({
        "event_id": q["event_id"],
        "driver_id": q["driver_id"],
        "priority": np.where(q["model_first"] == 1, FIRST, LATER),
        "review_score": q["model_score"],
        "reasons": q["reasons"],
        "reviewer_decision": "",
        "reviewer_notes": "",
    })


def example_misses(res: Results, col: str, k: int = 3) -> pd.DataFrame:
    t = res.test
    other = "model_first" if col == "threshold_first" else "threshold_first"
    picked = t[(t["review_worthy"] == 1) & (t[col] == 0) & (t[other] == 1)]
    # One example per kind of event first, so the table shows the variety of misses.
    picked = picked.sort_values("model_score", ascending=(col == "model_first"))
    picked = picked.groupby("scenario").head(1).head(k)
    return picked[["event_id", "what_video_showed", "peak_g", "model_score", "reasons"]]
