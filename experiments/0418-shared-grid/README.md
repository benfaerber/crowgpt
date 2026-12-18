# 0418 · Two listeners on the same random schedule

Two candidate listeners, one matched pair of reply delays at a
time. The [earlier timing rule](../0417-one-call-two-answers/)
got **63.0%** right after scheduled sounds and **45.9%** at
silent slots. Nine of ten recording pairs favored sounds.
The timings of the playback slots correspond across recordings.
We have no assurance that the same sounds were played.

[Plan](PLAN.md) · [All pairs and checks](results.json) · [Schedules](../0406-shared-schedules/)

## What makes a comparison?

Using only playback timestamps, align sessions of different birds
with matching scheduled rate and step. Require at least 50 matching
starts in an alignment, F1 at least 0.67, and resolve conflicts by
most support then highest F1. Use the estimated grid clock and
slot assignments from other birds' recordings, held out locally
in 0406. In both recordings require two seconds of quiet before
the slot, coverage of that history and 800 ms ahead, and no other
scheduled sound during that window. Count a pair of delays if
both birds next start at 100–800 ms. Apply the 0417 rule with
reference data only from the 26 earlier live sessions.

Of 19 eligible recording pairs, ten with seven birds have at least
ten shared starts after sound and ten after silence. The primary
test gives each of these ten pairs equal weight. A tie gets half
credit. Sessions, stimuli and listeners can appear in many trials.

| Estimate | After sound | At silent slot | Difference |
|---|---:|---:|---:|
| Joint answers | 667 | 231 | |
| **Assign two delays, equally weighted pairs** | **63.0%** | **45.9%** | **+17.1 pp** |
| Weight by joint answers | 64.8% | 48.3% | +16.5 pp |
| One delay alone, equal prior odds | 60.3% | 48.1% | +12.1 pp |
| Assign whole profiles from joint answers | 8/10 | 4/10 | |
| Half-second grid, four pairs | 63.0% | 42.7% | +20.3 pp |
| One-second grid, six pairs | 63.0% | 48.0% | +15.0 pp |

## What survives?

* The planned test passed. Shuffling whole references among
  the seven listeners across all their appearances gives
  p = .00336 for the accuracy difference, 335 of 99,999 draws
  as high with one added to numerator and denominator.
  **Holding each listener's entire set of periods and rates
  fixed leaves just four possible orders**, one as high as
  observed. Under that comparison p = .25. The data cannot
  distinguish all schedule and identity effects at once.
* Omitting one listener and every comparison involving that
  listener leaves +13.2 to +26.4 points. The differences are
  +11.8 with 25 ms bins and +12.7 with 100 ms bins.
* Also requiring the local playback detector to confirm the
  schedule gives 62.9% and 45.3%. Including any pair with at
  least one eligible trial of each kind gives 66.3% and 50.0%
  for 19 pairs across nine birds.
* These are other trials within the same study as 0417. Both
  sides here are on passive playback, but selection on having
  answered is different after sound and silence. Apparent
  transients in a recording could also shift detected starts.
  Treat the gap as a test of **timing information conditional
  on two starts**, without a causal effect on individual calls.

Run `run.py` after 0406 and 0415. Tests cover slot history,
coverage, unique alignments, mismatches, missing answers and
joint shuffles.

**What changed.** Retain empty slots in tests of individual
timing. A comparison among birds with the same timing regime
remains limited by small groups. Test the contrast within each
listener too.
