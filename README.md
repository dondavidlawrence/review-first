# Review First

**[Try the demo](https://donalddlawrence.com/review-first-demo.html)** — Prioritizes simulated dashcam events for human review; the reviewer makes any coaching decision.

![Review First demo screenshot: model ranks Event B first and Event A later; both have the same peak braking measurement.](docs/live-demo-screenshot-2026-12-22.jpg)

*Live demo screenshot: simulated sensor traces; human reviewers make coaching and fault decisions.*

Put the dashcam events most worth a reviewer's time at the top of the queue, and leave the call to the reviewer.

```
$ python -m review_first
                    method  Review First  reviewer-flagged events caught  reviewer-flagged events missed  ...
Threshold (peak g >= 0.50)           676                             283                             245
     Model (same workload)           676                             487                              41

  event forward sensor peak g    threshold  model score        model
Event A            Yes   0.54 Review First        0.068 Review Later
Event B            Yes   0.54 Review First        0.963 Review First
Event A             No   0.54 Review First        0.525 Review First
Event B             No   0.54 Review First        0.525 Review First
```

> **Simulated data only, and a prioritizer, not a judge.** Every event in this repo is made up by `review_first/simulate.py`. No carrier's data, video or policy is used. The tool orders a review queue. It never decides who was at fault and never decides whether a driver gets coached; the reviewer watches the video and makes that call.

## Why I built it

When I ran a fleet, I reviewed dashcam events myself, using the video, the speed trace and the g-force reading, and decided whether each one met our bar for a conversation with the driver. Most fleets sort that queue with a single rule: anything braking harder than some g-force gets watched first.

That rule treats these two events the same:

![Two simulated hard-braking events with the same speed and g-force](docs/same-gforce-two-events.png)

- **Event A:** a car cut in and the driver braked hard to avoid it. That is good driving.
- **Event B:** the driver had been following too closely for 15 seconds and had to brake. That is worth a conversation.

Both trucks were doing 54 mph and both braked at 0.54 g. Speed and g-force can tell a manager which clips to watch first. They can't tell anyone who was at fault, or whether the driver did the right thing. This demo shows how far a model can improve the order of the queue, where it still misses, and why the decision stays with the person watching the video.

## How it works

1. **Simulated events (`simulate.py`).** 5,000 hard-braking clips from 140 simulated drivers. Each clip is 20 seconds of sensor data at 10 readings a second (speed, braking g-force, and the time gap to the vehicle ahead), like the window a dashcam saves when braking passes 0.30 g. About one truck in four has no forward camera or radar, so it has no gap reading. Map speed limits are wrong on 15% of events, and forward sensors drop out now and then, because real data is messy.
   Each clip also records what the video showed (seven kinds, from a normal stop to following too closely) and whether a reviewer who watched it wanted a conversation with the driver. Neither method ever sees those two fields. They are only used to grade the queue.
2. **Features (`features.py`).** Each clip becomes 12 numbers a reviewer would scan: peak g-force, speed, how long the braking lasted, whether the truck was already slowing, speed over the posted limit, and from the forward sensor, the gap 10 seconds before braking, seconds spent under 2 seconds behind the vehicle ahead, how suddenly the gap shrank, and whether a forward collision warning fired.
3. **Two ways to order the queue (`rank.py`).**
   - **Threshold:** Review First when peak braking is 0.50 g or more.
   - **Model:** a small gradient-boosted tree model (scikit-learn) that scores each event from 0 to 1. It is trained on 70% of the drivers and graded on the other 30%, so it never sees the drivers it is tested on.
4. **A fair comparison (`evaluate.py`).** A reviewer has only so many hours, so the model gets exactly as many Review First slots as the threshold fills. Then both are graded on the same question: of the events the reviewer wanted to talk about, how many did each one put first, and which kinds did each one miss?
5. **The queue (`docs/review_queue.csv`).** Every event gets a priority, a score, and plain-word reasons drawn from the sensors ("Under 2 s behind the vehicle ahead for 15 s before braking"). The `reviewer_decision` and `reviewer_notes` columns are left blank on purpose. Review Later means later, not never.

## Run it

Python 3.10 or later.

```bash
pip install -r requirements.txt
python -m review_first                 # writes output/review_queue.csv, results.md and two charts
python -m review_first --events 10000 --seed 3 --out runs/seed3
python -m unittest -v tests.test_review_first
```

The committed sample in `docs/` is the default run (5,000 events, seed 7).

## What it showed

At the same workload of 676 Review First slots, on 1,524 held-out events:

| Method | Reviewer-flagged events put first | Missed | Review First events the reviewer flagged |
|---|---|---|---|
| Threshold (0.50 g) | 283 of 528 (54%) | 245 | 42% |
| Model | 487 of 528 (92%) | 41 | 72% |

![What each method missed, by what the video showed](docs/misses-by-kind.png)

- **The threshold misses quiet risk.** Following too closely and driving too fast for the road often end in a moderate stop, under 0.50 g. The threshold left 114 close-following events and 79 too-fast events in Review Later. The model caught nearly all of them because it looks at what happened before the brakes went on.
- **The threshold spends slots on noise.** It put 143 potholes and sensor bumps first. In this simulation a real braking event lasts a second or more and a bump lasts a fraction of one, and the model learned to skip them.
- **The model misses too.** It sent 16 cut-ins that the reviewer did want to discuss to Review Later, because a sudden gap drop usually means someone else moved in. And 20 of the 24 normal stops the reviewer flagged were missed by both methods: those stand for things only the camera shows, like a phone in hand or a missing seat belt. No speed or g-force number will find them.
- **Without a forward sensor, the model can't separate Event A from Event B.** It gets the same numbers for both and gives them the same score. On those trucks, 61% of its Review First queue needed a conversation, against 78% on trucks with the sensor.

These numbers come from simulated data where the patterns are known ahead of time, so they show the method, not what a real fleet would get. On real data, the same comparison would need a few months of events that reviewers had already scored.

Full tables, with example misses from each method: [docs/results.md](docs/results.md).

## What it doesn't do

- **It doesn't decide fault.** A sensor can say the gap shrank suddenly. Only the video can say a car cut in.
- **It doesn't decide coaching.** The output is an order to watch in. The reviewer decides what, if anything, to say to the driver.
- **It doesn't score drivers.** Driver history is deliberately left out of the model, so a driver isn't pushed up the queue for past events rather than this one.
- **It isn't tuned to any vendor's hardware.** The 0.30 g trigger, the 0.50 g threshold and the 2-second gap are simulation settings, not standards. A fleet would set its own.

## Project layout

```
review_first/
  simulate.py   simulated 20-second sensor windows, seven kinds of event
  features.py   the 12 numbers per event
  rank.py       threshold and model
  evaluate.py   same-workload comparison, misses by kind, the review queue
  explain.py    plain-word reasons shown to the reviewer
  report.py     docs/results.md
  charts.py     the two charts
tests/          11 checks, including that the decision column stays blank
docs/           the sample run
```
