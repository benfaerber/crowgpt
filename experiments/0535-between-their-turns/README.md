# 0535 · No posture advantage between rapid turns

Requiring both birds to stay within 50 mm of their
positions and present two calls within one second
gave **50.9%, 45.2% and 50.0%**. The 55% target failed
in both larger groups. The beak-to-tail-base measurement
of 0534 works better on calls separated by many seconds.

[Plan](PLAN.md) · [Every duration and date](results.json) · [Earlier assignment](../0534-a-callers-posture/README.md)

### Changing the pairs

In each recording pair the closest available main calls
from different birds, requiring over 10 ms clear of any
other bird's marks. Use each call once per bin. Make a
separate pairing for the whole first second. The two
candidates are the actual speakers of those two calls.
As in 0534 assign them to maximize their summed mean
3D beak to tail-base distances. Half credit for ties.

| Onset separation | A | B | C |
|---|---:|---:|---:|
| Up to .3 s | .512 | .504 | .400 |
| Over .3 through 1 s | .509 | .454 | .483 |
| Over 1 through 3 s | .515 | .521 | .544 |
| Over 3 and under 10 s | .515 | .541 | .554 |
| At least 10 s | .582 | .600 | .643 |
| Up to 1 s, any movement | .512 | .457 | .500 |
| Up to 1 s, within 50 mm | .509 | .452 | .500 |

The last line used 1,120, 504 and 66 pairs. Measure
displacement of median tag position between calls for
each bird. Tightening to 20 mm gave .510, .447 and
.500. Also requiring median tag speed below or equal
to 50 mm/s in all four tracks gave .495, .480 and
.393. Excluding intervening marks gave .510, .472 and
.459. With no other marks from either speaker in the
surrounding second it gave .526, .462 and .522.

There was little evidence that the specific landmark
explained the failure. In the two larger cohorts
switching from the mean to the first or last frame,
using head to tag or tag to tail base, or normalizing
by the summed length of three body segments gave
.464–.517 with the primary restrictions. At separations
of at least ten seconds, even the 50 mm subset gave
.564, .570 and .605 (535, 540 and 38 pairs). The birds
may have moved and returned. Time, orientation, perch
and activity can change together. Pairs can reappear
across analyses, and there are only three groups.

Run `python run.py` with 0524's inputs and packages.
Variant arrays give first, last, head-to-tag, tag-to-base
and normalized length in that order.

**What changed.** Treat posture as a clue about slower
behavioral state. Remove it as a stand-alone timing
marker for rapid changes of speaker.
