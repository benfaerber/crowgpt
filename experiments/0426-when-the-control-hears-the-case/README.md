# 0426 · The nearest control can count the case as its answer

A marmoset starts a call, and a youngster interrupts it. Find
the closest similar adult call without an interruption. If it
comes just **before** the interrupted call, that very call can
become the answer to the comparison. Across the 819 interruptions
in 0425, the interrupted call was inside **15.35%** of the nearest
controls' response windows and the only adult start in **14.33%**,
weighting youngsters equally.

[Plan](PLAN.md) · [Measurements](results.json) · [Matching rules](../0425-same-point-in-the-call/)

## A test with fictitious interruptions

For each interrupted adult call take its eligible uninterrupted
matches in turn. Place the youngster at the same offsets relative
to the end of each. Nothing actually interrupted that adult.
Now search for controls again, applying the same rules around
this new focal point, with the original controls free to serve in
the comparison. Repeat the ten-second analysis for every such
placement with support. Average placements within each original
case, then use the 0425 weights.

| Comparison | Cases | Focal | All controls | Nearest | Gap using nearest |
|---|---:|---:|---:|---:|---:|
| Original | 819 | 31.92% | 32.38% | 38.44% | −6.53 pp |
| Original with support for a fake | 787 | 32.65% | 33.08% | 39.38% | −6.73 pp |
| 9,641 fake placements | 787 | 32.89% | 32.66% | 36.01% | −3.13 pp |
| Original, ≥20 s apart | 815 | 31.89% | 31.07% | 30.25% | +1.63 pp |
| 9,633 fake placements, ≥20 s apart | 784 | 32.98% | 32.27% | 32.11% | +0.87 pp |

In all five cohorts, the fictitious interruptions gave a larger
deficit with nearest controls than with all controls. The average
change of **−3.36 points** met the planned three-point criterion.
Omitting the interrupted call itself from the nearest controls'
outcome turns the original gap to +7.80 points. This adjustment
removes a known start from just one side. It illustrates the
problem but would be asymmetric as an estimator.

## Other ways to select nearby calls

Requiring a match on each side and averaging the two closest
leaves a −1.18 point gap for real interruptions with 694 cases.
Also requiring 20 s separation gives +3.83 points for 673 cases.
With both recent histories matched the nearest difference is
−3.81 points, changing to −1.39 with separation. Among the fake
placements, switching from all to nearest changes the gap by
−4.40 points for one-pulse and −2.95 for two-pulse calls.

The fake examples preserve actual adult and youngster schedules,
and reuse calls. They demonstrate a bias that can be large
enough to influence the conclusion. They cannot identify the
entire real gap as an artifact. All estimates condition on
observed call structure, which an interruption could change.

Run `run.py` after 0425. Direct interval checks and agreement with
the earlier main and nearest totals are required. The tests include
ties at interval endpoints, a case as the sole response and a new
match search for each artificial interruption.

**What changed.** Separate the scoring windows of a case and
its controls. The nearest-control deficit is too sensitive to
this choice to support a claim about parental correction.
