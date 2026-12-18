# Review First: sample results

Simulated data only: 5000 hard-braking events, seed 7. The model trained on
3476 events and is graded on 1524 events from drivers it never saw.
"Reviewer flagged" means the simulated reviewer watched the video and wanted a conversation
with the driver. Neither method sees that, or the video.

## The two events

| event | what the video shows | forward sensor | peak g | speed (mph) | threshold | model | reasons shown to the reviewer |
|---|---|---|---|---|---|---|---|
| Event A | Avoided a cut-in | Yes | 0.54 | 54 | Review First | Review Later | Braking 0.54 g from 54 mph; Gap ahead shrank suddenly just before braking (seen when a vehicle moves in; confirm on video) |
| Event B | Following too closely | Yes | 0.54 | 54 | Review First | Review First | Braking 0.54 g from 54 mph; Under 2 s behind the vehicle ahead for 15 s before braking |
| Event A | Avoided a cut-in | No | 0.54 | 54 | Review First | Review First | Braking 0.54 g from 54 mph; No forward sensor on this truck: speed and g-force only |
| Event B | Following too closely | No | 0.54 | 54 | Review First | Review First | Braking 0.54 g from 54 mph; No forward sensor on this truck: speed and g-force only |

With a forward sensor, the gap before braking separates the two events, so the model can put
Event B ahead of Event A. Without one, the model gets the same numbers for both and gives them
the same score. Neither result says who was at fault. The video does that.

## Same workload, different queue

Both methods fill 676 Review First slots out of 1524 events.

| method | Review First | reviewer-flagged events caught | reviewer-flagged events missed | share of reviewer-flagged events caught | share of Review First the reviewer flagged |
|---|---|---|---|---|---|
| Threshold (peak g >= 0.50) | 676 | 283 | 245 | 54% | 42% |
| Model (same workload) | 676 | 487 | 41 | 92% | 72% |

The threshold put 283 of the reviewer-flagged events first;
the model put 487 first. These numbers come from simulated
data where the patterns are known, so read them as a demonstration of the method, not as a
forecast for a real fleet.

## What each one missed

Reviewer-flagged events left in Review Later, by what the video showed:

| what the video showed | reviewer flagged | threshold missed | model missed | both missed |
|---|---|---|---|---|
| Following too closely | 219 | 114 | 1 | 0 |
| Too fast for the road | 139 | 79 | 0 | 0 |
| Normal stop (light or traffic) | 24 | 24 | 20 | 20 |
| Late braking (closing on slower traffic) | 105 | 16 | 0 | 0 |
| Animal or debris in the road | 16 | 7 | 4 | 1 |
| Avoided a cut-in | 25 | 5 | 16 | 4 |

Examples the threshold missed and the model caught:

| event | what the video showed | peak g | model score | reasons |
|---|---|---|---|---|
| E02493 | Following too closely | 0.40 | 0.98 | Braking 0.40 g from 46 mph; Under 2 s behind the vehicle ahead for 15 s before braking; Forward collision warning before braking |
| E04245 | Late braking (closing on slower traffic) | 0.46 | 0.96 | Braking 0.46 g from 44 mph; Under 2 s behind the vehicle ahead for 8 s before braking; Forward collision warning before braking |
| E02586 | Too fast for the road | 0.39 | 0.96 | Braking 0.39 g from 51 mph; 7 mph over the posted limit before braking |

Examples the model missed and the threshold caught:

| event | what the video showed | peak g | model score | reasons |
|---|---|---|---|---|
| E01685 | Avoided a cut-in | 0.54 | 0.02 | Braking 0.54 g from 62 mph; Gap ahead shrank suddenly just before braking (seen when a vehicle moves in; confirm on video) |
| E00516 | Animal or debris in the road | 0.72 | 0.10 | Braking 0.72 g from 45 mph |
| E01479 | Following too closely | 0.66 | 0.13 | Braking 0.66 g from 60 mph; No forward sensor on this truck: speed and g-force only |

## What each one put first that the reviewer cleared

Review First events where the reviewer watched the video and found nothing to discuss:

| what the video showed | threshold put first | model put first |
|---|---|---|
| Pothole or sensor bump | 143 | 0 |
| Avoided a cut-in | 127 | 61 |
| Animal or debris in the road | 85 | 65 |
| Normal stop (light or traffic) | 12 | 22 |
| Too fast for the road | 11 | 20 |
| Late braking (closing on slower traffic) | 10 | 12 |
| Following too closely | 5 | 9 |

## With and without a forward sensor

| forward sensor | events | reviewer flagged | threshold caught | model caught | model Review First the reviewer flagged |
|---|---|---|---|---|---|
| No | 437 | 156 | 57% | 96% | 61% |
| Yes | 1087 | 372 | 52% | 91% | 78% |

Without a forward sensor, the model can't tell a cut-in from close following, so it sends
both forward and more of its Review First queue turns out to need nothing. That is the
honest limit of speed and g-force: they can rank what to watch, not explain what happened.

## Threshold used

Review First when peak braking is 0.50 g or more. The dashcam saves a clip at 0.30 g,
so every event here is at least 0.30 g.
