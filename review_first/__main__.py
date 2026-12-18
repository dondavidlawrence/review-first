"""Run the Review First demo: python -m review_first [--out DIR] [--events N] [--seed S]"""

from __future__ import annotations

import argparse
from pathlib import Path

from .charts import misses_chart, same_gforce_chart
from .evaluate import review_queue, run
from .report import write_report


def main() -> None:
    ap = argparse.ArgumentParser(description="Rank simulated dashcam braking events for human review.")
    ap.add_argument("--out", default="output", help="folder for the queue, report and charts")
    ap.add_argument("--events", type=int, default=5000, help="how many events to simulate")
    ap.add_argument("--seed", type=int, default=7, help="random seed")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res = run(n_events=args.events, seed=args.seed)

    review_queue(res).to_csv(out / "review_queue.csv", index=False)
    (out / "results.md").write_text(write_report(res, args.events, args.seed))
    same_gforce_chart(out / "same-gforce-two-events.png")
    misses_chart(res, out / "misses-by-kind.png")

    print(res.summary.to_string(index=False))
    print()
    print(res.pair[["event", "forward sensor", "peak g", "threshold", "model score", "model"]]
          .to_string(index=False))
    print(f"\nWrote review_queue.csv, results.md and two charts to {out}/")


if __name__ == "__main__":
    main()
