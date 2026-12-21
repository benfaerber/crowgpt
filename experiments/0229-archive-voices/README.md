# 0229 · Independent rattle search without a pulse filter

A three-second sound search kept nearly all the separation between
[0223](../0223-distinct-trains/README.md)'s clear and incompatible examples.
**Finding the right file was easier than finding the reviewed event.**
The peak included the marked center in 23 of 55 clear examples. In 53
files with alternative windows that was 21 hits, compared with an
expectation of 6.45 under a uniformly chosen window per file.
[Plan](PLAN.md) · [Results](results.json)

## Checks

The resumed bank contains 461,619 windows from 44,934 distinct 0220
entries. The 0220 decoded hashes are unique. Each ID and window order
was checked against the index. Energies and all 1,024 features are
finite. Maximum end discrepancy versus the other sampling rate was
two 48 kHz samples. Limit the search to the first 300 seconds. Start
on a three-second grid and align the last three seconds with the end,
allowing an overlap. Pad the 2,779 shorter files with zeros.

Apply the frozen 0213 American Crow model. Recording maximum ranks a
clear over an incompatible example in .975 of pairs, versus .980 for
the highest window overlapping the marked center, .981 for the original
centered audio. The time reference is the midpoint of the first and
last independently found pulses, with a half-open window.

| Earlier review | Files | Max positive | Positive at midpoint | Peak covers midpoint |
|---|---:|---:|---:|---:|
| Clear | 55 | 55 | 55 | 23 |
| Possible | 31 | 28 | 23 | 9 |
| Incompatible | 32 | 15 | 2 | 0 |

The incompatible judgment refers to one particular event. A different
window in the file can contain a real rattle. Longer files give the
model more chances to fire. The 0223 sample was already selected for a
regular pulse pattern. These ranks cannot estimate precision on random
audio or establish which animal made a sound.

## New leads

Exclude the 121 original candidates and 30 weaker comparisons. Among
44,783 remaining files, 5,568 scored above zero, 1,062 above four and
523 above six. The 21,783 remaining American Crow entries yielded
2,032, 510 and 311 respectively. Of those 311, **177** had no
candidate at all in the 0220 pulse index. These are unverified leads.
Scores are signed margins. Thresholds are for sizing the search only.
Shared audio may remain within and across sources.

Use the representation BirdNET environment with one BLAS thread.
Run `bank.py` after 0220, then `run.py` after 0223. The scored windows
and input bank remain in the local data directory.

**What changed.** The local bank is ready for timing and retrieval
tests on whole recordings. Use recording-level claims for a file
maximum. Validate event timing separately before using it for a
possible interaction.
