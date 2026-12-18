# 0413 · Who breaks the silence next?

After quiet across **all eight** zebra finches the later days
again give four two-way links, all four partners. The partner
advantage rose **3.77 percentage points**, short of our specified
five. A single early day and three later days in one flock give
little information on the range of possible changes.

[Plan](PLAN.md) · [Estimates by direction](results.json) · [Without the rest of the flock](../0412-in-a-flock/)

## First other caller after two seconds of joint quiet

Exclude any opener preceded in those two seconds by a marked
start anywhere in the flock. The first other bird must enter
at 100–800 ms. A different bird entering too soon also blocks
credit. No credit for simultaneous first responders. Subtract
the fraction at nearby quiet times with the same coarse history
for the candidate responder. Compute a mean within each directed
link then give each such link the same weight, retaining negative
scores. A single opener can be an opportunity for many birds.
The comparison with control times can differ by candidate.

| Data | Partner excess | Other excess | Gap | Mate directions flagged | Other directions flagged |
|---|---:|---:|---:|---:|---:|
| Finches day 1 | +1.89 | +1.36 | +0.52 | 2/8 | 6/48 |
| Day 7 | +4.59 | −0.31 | +4.90 | 3/8 | 0/48 |
| Day 11 | +4.76 | −0.12 | +4.88 | 3/8 | 0/48 |
| Day 18 | +1.67 | +0.46 | +1.21 | 1/8 | 0/48 |
| Later days pooled | +4.18 | −0.10 | +4.29 | 8/8 | 0/48 |
| Rooks A | +2.12 | +0.25 | +1.87 | 5/18 | 4/192 |
| Rooks B | +1.12 | +0.63 | +0.49 | 1/4 | 2/38 |

Excesses and differences are in percentage points, computed
before rounding. All directions have at least one match.
All 56 finch directions have enough data for the block check
on the first day and on the pooled later days, 49 on day 18.
One link on the last day has only five matched openings in one
direction. Rooks A have sufficient observations for 196/210
directions and B for 42/42. Flags use the block check in 0410.

## How specific is the effect?

* Among 24 possible one-to-one female–male assignments, the
  retrospective finch pairing ranks fifth on day 1, first on
  days 7 and 11, sixth on day 18 and first across the later
  days. Considering only same-sex alternatives to the mate,
  the other-bird excess is +1.15 points on day 1 and −0.02
  across the later days.
* Letting the opener's own repeat block a reply leaves only
  two of the four later pairs flagged both ways. The later
  gap stays positive at +3.74 points. It is +0.66 on day 1.
* Pairwise scoring in 0412 flagged nine other links both ways
  on day 1 and none later. After requiring whole-flock silence
  and the first response, just one such early link remains.
  The same choices also change how many openings are available.
* Letting unidentified starts and song interrupt or take the
  first turn reduces the rook partner excesses to +1.54 points
  in A and +1.11 in B. One partner link in A and none in B
  pass both ways, as with named non-song calls only.

Prior work on these finches describes the development of
selective interactions. This calculation asks how dependent the
result is on ignoring other speakers. It cannot remove an unheard
common event, shared activity or an observer's choice of labels.
The flags are descriptive and involve many related comparisons.

Run `run.py` in the 0412 environment. Two-bird tests recover the
matched counts and outcomes from 0397, including ties. Other
tests cover a third bird, an unknown and a repeat.

**What changed.** Keep the quiet-flock and competition checks.
The later finch links survive them. Evidence for a dense early
network depends heavily on how the surrounding flock is counted.
