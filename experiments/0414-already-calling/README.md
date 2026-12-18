# 0414 · What if the listener has already called?

In all ten female zebra finches, a predicted playback was
followed by more calls than a predicted silence **both** after
quiet and when the bird had just called. The difference between
the effects was +2.86 starts per 100 slots. Only six of ten
showed the positive difference. It missed the planned target.

[Plan](PLAN.md) · [Results](results.json) · [Schedule reconstruction](../0406-shared-schedules/)

## A possible reply to the live bird

From the listener's point of view a sound might have answered her.
Here the timing was set by a playback schedule. Estimate the
occupied and empty slots from the schedules in other sessions,
without needing the playback detector to pick up the sound while
the live bird is calling. Keep slots with no other predicted sound
within two seconds on either side in the 13 sessions passing the
reconstruction checks. The last listener start must be 100–800 ms
earlier or more than two seconds earlier. Score the **number of
listener starts** 100–800 ms after the slot.

| Listener | Empty slots | Occupied | Starts per 100 empty | Per 100 occupied | Change |
|---|---:|---:|---:|---:|---:|
| Quiet | 262,502 | 24,281 | 6.24 | 19.71 | +13.47 |
| Recently called | 24,388 | 2,527 | 15.09 | 31.42 | +16.32 |

These are weighted means over half-hour blocks with all four
combinations. The weight is the reciprocal of the sum of inverse
cell sizes. Average sessions per bird then give equal weight to
each bird. Despite the large counts there are only ten listeners
and they share pieces of playback schedules. Flipping bird signs
for the interaction gives two-sided p = .463. The separate increases
give one-sided p = .001 each, conditional on these schedules.
In the recent group the live bird had last called 444 ms before
empty slots and 442 ms before occupied ones.

## Did early replies displace later calls?

| Window | Quiet effect | Recent effect | Recent minus quiet |
|---|---:|---:|---:|
| 100 to under 300 ms | +6.29 | +7.49 | +1.21 |
| 300 to under 500 ms | +4.80 | +5.99 | +1.19 |
| 500 through 800 ms | +2.38 | +2.84 | +0.46 |
| Over 800 ms through 2 s | +1.84 | +3.08 | +1.24 |
| 100 ms through 2 s | +15.30 | +19.40 | +4.10 |

No compensating drop appears through two seconds on average.
The difference between states varies. It is +1.98 on half-second
grids, +6.96 on the one-second grids with only four birds, +1.70
for unanimous schedule estimates, and +3.49 with local playback
confirmation. The probability of any response instead of the
count gives a contrast of +2.15 percentage points. Starting at
250 ms to reduce overlap gives +2.23 calls per 100 slots.

The planned pre-slot check gives +0.15, but the quiet group
cannot by definition have an event in this period. An added
comparison 2900–2200 ms before the slot, outside both definitions,
gives −1.16. Availability of controls varies, the previous state
is observed, schedule errors can depend on the session and
overlapping calls can be missed. All these effects concern
detected starts. They do not show a bird interpreted a sound as
a reply, or how a particular call would have changed.

Run `run.py` after 0406. Tests cover clock boundaries, empty and
predicted slots without local detections, and block weighting.

**What changed.** Retain active listeners when measuring excess
calls, with a separate baseline. These results give little reason
to expect a reliably larger effect as soon as a bird has called.
