# 0534 · A single distance almost matches the posture model

Between two different birds' calls in the same recording,
the caller tends to have a greater beak-to-tail-base
distance than when the other bird is calling. One measure
selected in group A transferred to B and C at **61.5%
and 67.6%**. It was above half on all six transfer dates.
The shortest comparisons are much less convincing.

[Plan](PLAN.md) · [Individual birds and all 30 scores](results.json) · [Full posture model](../0529-watching-a-quiet-movie/README.md)

### The choice

Each comparison gives two labeled main calls with
different speakers and no other bird marked within
10 ms. For each of the two birds measure the mean
3D distance from its beak to the base of its tail
during each call. Assign the calls so that the sum
of the distances for the two selected callers is
larger. A stable difference in body length cannot
decide it. The other candidates in the file are
ignored. This is an assignment between two known
speakers, not open identification.

Choose among ten distances, ten vertical differences
and ten vertical direction cosines, with either sign,
using only assignment accuracy in A. All five landmarks
are tracked estimates. Earlier work had seen aggregate
performance of a learned model in all three groups.

| Group | Correct | Distance | Learned score | Both stay within 50 mm |
|---|---:|---:|---:|---:|
| A | 2,932/4,929 | .595 | .603 | 407/741 |
| B | 2,231/3,630 | .615 | .629 | 345/600 |
| C | 583/863 | .676 | .699 | 14/25 |

The median advantage of the correct assignment was
2.94, 4.81 and 7.13 mm respectively. Each of the ten
birds showed a positive median difference individually.
The distance was also informative at the first frame
alone (.583, .606, .660). Within-clip change from first
to last frame scored only .505, .536 and .532.

The first available call is paired with the next unused
one from a different bird. Long bouts can make these
calls far apart. Only 174, 55 and 7 pairs were within
one second. They yielded 96, 24 and 3 correct. Position,
neck extension, posture and reconstruction error can
all change the apparent distance. This does not yet
show that a bird stretches for the call itself.

Run `python run.py` after 0529. The repeated events
come from the same groups used for model development.

**What changed.** Keep this simple posture baseline.
Test rapid switches with a pairing rule that prioritizes
nearby events.
