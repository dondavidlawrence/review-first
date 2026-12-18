"""Write the results as Markdown, so they can be read on GitHub without running anything."""

from __future__ import annotations

import pandas as pd

from .evaluate import Results, example_misses
from .rank import THRESHOLD_G


def md_table(df: pd.DataFrame, index: bool = False) -> str:
    if index:
        df = df.reset_index()
    df = df.rename(columns={"what_video_showed": "what the video showed",
                            "peak_g": "peak g", "model_score": "model score", "event_id": "event"})
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, row in df.iterrows():
        cells = [f"{v:.2f}" if isinstance(v, float) else str(v) for v in row.tolist()]
        lines.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
    return "\n".join(lines)


def write_report(res: Results, n_events: int, seed: int) -> str:
    s = res.summary.set_index("method")
    thr, mod = s.iloc[0], s.iloc[1]
    pair = res.pair.drop(columns=["model score"])
    misses = res.misses.rename(columns={"threshold_missed": "threshold missed",
                                        "model_missed": "model missed",
                                        "both_missed": "both missed"})
    ex_t = example_misses(res, "threshold_first").rename(columns={"what_video_showed": "what the video showed"})
    ex_m = example_misses(res, "model_first").rename(columns={"what_video_showed": "what the video showed"})
    return f"""# Review First: sample results

Simulated data only: {n_events} hard-braking events, seed {seed}. The model trained on
{res.n_train} events and is graded on {len(res.test)} events from drivers it never saw.
"Reviewer flagged" means the simulated reviewer watched the video and wanted a conversation
with the driver. Neither method sees that, or the video.

## The two events

{md_table(pair)}

With a forward sensor, the gap before braking separates the two events, so the model can put
Event B ahead of Event A. Without one, the model gets the same numbers for both and gives them
the same score. Neither result says who was at fault. The video does that.

## Same workload, different queue

Both methods fill {int(thr['Review First'])} Review First slots out of {len(res.test)} events.

{md_table(res.summary)}

The threshold put {int(thr['reviewer-flagged events caught'])} of the reviewer-flagged events first;
the model put {int(mod['reviewer-flagged events caught'])} first. These numbers come from simulated
data where the patterns are known, so read them as a demonstration of the method, not as a
forecast for a real fleet.

## What each one missed

Reviewer-flagged events left in Review Later, by what the video showed:

{md_table(misses, index=True)}

Examples the threshold missed and the model caught:

{md_table(ex_t)}

Examples the model missed and the threshold caught:

{md_table(ex_m)}

## What each one put first that the reviewer cleared

Review First events where the reviewer watched the video and found nothing to discuss:

{md_table(res.extra, index=True)}

## With and without a forward sensor

{md_table(res.by_sensor)}

Without a forward sensor, the model can't tell a cut-in from close following, so it sends
both forward and more of its Review First queue turns out to need nothing. That is the
honest limit of speed and g-force: they can rank what to watch, not explain what happened.

## Threshold used

Review First when peak braking is {THRESHOLD_G:.2f} g or more. The dashcam saves a clip at 0.30 g,
so every event here is at least 0.30 g.
"""
