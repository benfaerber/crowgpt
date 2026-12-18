# 0353 · Partners and other neighbours

Which comes first on a rook's timing list, its mate or another bird
seen sitting close to it? **The mate won 92.3% of these comparisons**
using the first second. Using starts separated by 2–12 s, it won
63.8%. Association with ordinary neighbours looked different. There
the longer window did a little better. The planned test for
ordinary neighbours fell short.

[Plan](PLAN.md) · [Results](results.json) · [Timing measure](../0340-social-timing/README.md)

## Two observations of the same 15 birds

During recording sessions in A, an observer checked which birds were
close at 15-minute intervals. The authors pooled three kinds of contact,
including birds close enough to groom and those within a metre on
the ground. The supplementary drawing covers 2020 and 2021. Our timing
data are from 2020 only. One partnership changed in 2021. We never use
that new pair as a rival.

There are 61 visible links, including nine 2020 partner links and
the later link. For the remaining 51, compare each observed neighbour
with a bird that had **no visible link** to the focal bird. Exclude
all partners. We can do this for 14 of the birds. Separately, for
each of 12 partnered birds, compare each mate with the other observed
neighbours. Score ties as half and average over rivals, then eligible
targets, then focal birds.

| Higher-scoring bird | Comparisons | First second | 2–12 s | First relative to later |
|---|---:|---:|---:|---:|
| Neighbour vs unconnected, excluding mates | 485 | 65.1% | 70.8% | 56.8% |
| Same, sex-matched rivals | 220 | 57.7% | 67.7% | 51.6% |
| Same, removing both birds in the new pair | 315 | 68.3% | 70.7% | 64.0% |
| Mate vs connected nonmate | 121 | 92.3% | 63.8% | 94.2% |
| Same, sex-matched rivals | 60 | 95.8% | 66.0% | 98.3% |
| Mate vs thickest nonmate link in the drawing | 18 | 100% | 58.3% | 100% |

The comparisons overlap. In the last row, nine links contribute both
directions. The strongest rival comes from the approximate picture
widths. That choice can be sensitive to small errors.

For the primary neighbour test, redraw 17 entire dates 10,000 times.
The middle 95% is 56.5–70.8%. Relabel the timing network in all 96
ways that preserve sex and the 2020 partner structure. Six assignments
match or beat the real one, **p = .0625**. This misses the planned .05
cutoff. For 2–12 s, only the original assignment scores as high. This
was a secondary comparison. Even a perfect result would give p = 1/12
if the two birds that became partners in 2021 were also fixed. The
mate-versus-neighbour date intervals are 83.4–94.7% for the first
second and 56.5–73.2% for 2–12 s.

## How much did proximity explain?

**The lines themselves already predict partnerships.** By approximate
width alone a mate outranked a connected nonmate 95.1% of the time.
Binary proximity leaves large differences in how much time birds spent
together. An unknown frequency of shared activities and the observer's
knowledge of the birds can both influence the comparison. It would
take simultaneous location measurements to say what timing adds at
a given distance. The drawing cannot support that claim.

## Checking a measurement from a drawing

Neither the annotation archive nor the associated code provided a
raw proximity table. We extracted the 1024 pixel drawing from Figure
S5, measured neutral ink along each straight segment between labels,
and provisionally called 65 links. Collinear nodes and occluded lines
make nine segments worth checking. Of the 512 binary possibilities
for those, exactly one matched the sex-specific distributions of degree,
closeness, clustering and betweenness in the adjacent panel. It removed
four spurious traces. We froze that reconstruction before comparing it
with calls. This is a consistency check, not proof of correct transcription.

We also toggled each of the 95 possible nonpartner edges in turn,
including absent ones. First-second neighbour scores ranged from
61.2 to 68.0%, mate scores from 90.2 to 94.3%. This is a follow-up.
Line darkness is in arbitrary image units and does not estimate how
many times birds sat together.

## Reproduce

With the local 0340 inputs and supplement, run from the repository root

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0353-perch-neighbors
src=data/experiments/0340-social-timing
pdfimages -f 12 -l 12 -png "$src/supplement.pdf" "$src/f"
"$py" "$d/trace_scans.py"
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
```

The reader verifies the digest of the recovered graph. Scores in each
array use the order in the table. The figure and graph remain in the
local data directory. The panel summaries are checks on the reconstructed
binary network, independent of the timing analysis.

**What changed.** Use connected neighbours as the comparison when
testing partner-specific timing. Treat slower co-activity as a possible
indicator of proximity. Obtain finer position data before attributing
the short-window difference to coordinated turn taking.
