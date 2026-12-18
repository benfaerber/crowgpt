# 0500 · What's in a filename?

**Recovered all 15 comparisons** in [0499](../0499-same-sounds-different-history/)
from the raw trials, including the 188 vs 40 split on
discordant decisions. Many different filenames appear
to reuse the same opening sound. We can now check the
effect of excluding those sounds from history tests.

[Plan](PLAN.md) · [Results](results.json)

## What matches the audio library?

[0498](../0498-the-first-recording/) verified that
the leading two digits of the final list identify the
opening recording in **150/150** available reference
spectrograms from the other task. Of those exact names,
142 also occur here. Apply the convention to all 38,081
distinct filenames of the 11-type task. A proposed opening
is counted only if type, speaker label and number resolve
to a single recording. A complete list requires three
two-digit indices for song or begging and six for the
other categories, all matching uniquely. Manual annotations,
sequences in a single source file and cuts can complicate
the correspondence.

| Call | Files | Opening identified | Different openings | Complete list |
|---|---:|---:|---:|---:|
| So | 3,499 | 3,319 | 177 | 3,120 |
| DC | 3,851 | 3,851 | 600 | 3,851 |
| LT | 3,601 | 3,137 | 199 | 2,738 |
| Te | 3,914 | 3,914 | 608 | 3,914 |
| Tu | 3,926 | 3,914 | 239 | 3,844 |
| Th | 3,844 | 3,556 | 290 | 3,556 |
| Ag | 3,011 | 2,868 | 195 | 2,787 |
| Di | 1,607 | 1,392 | 18 | 1,392 |
| Wh | 3,387 | 3,206 | 167 | 2,726 |
| Ne | 3,567 | 3,118 | 501 | 2,489 |
| Be | 3,874 | 2,245 | 120 | 1,160 |
| Total | 38,081 | 34,520 | 3,114 | 31,577 |

1,868 nonstandard lists include letters, separators,
partial numbers or lengths inconsistent with this
convention. 4,636 regular lists have at least one
missing or ambiguous number. There are 3,099 different
inferred recordings anywhere in **complete** lists.
The first-position count uses more lists. These counts
are indices, not independent vocalizations. Later positions
are inferred from names alone.

## Newness is relative to what we can trace

Read 245,174 starts from the twelve listeners. This includes
68,291 earlier or additional starts without a full
voice label and component list. None of these is a scored
trial. Each listener has some of them, so we cannot certify
that a bird has never been presented a recording. Keep a
separate flag for that call type on abbreviated trials,
treating NC as a possible nest label. Keep unknown speaker
codes as written. No repairs based on similar spellings.

For every scheduled trial track whether its filename,
voice × type, speaker alone, opening, opening anywhere
in a list, or any listed component has occurred before.
Also flag any previous incomplete names of the same
voice × type. Recompute this against three other histories,
previous eligible trials, previous actual rewards, and
**any** eligible trial including future dates. Check
every start, including those rejected from analysis.

## Independent check on matched choices

Use the same literal schedule but derive interruptions
from the correctness and reward assignment and reapply
the interval filter by the alternative algorithm in
[0478](../0478-what-the-decoder-can-see/). Verify
the order, clock times, box labels, names, choices and
first-occurrence flags for all 171,352 scheduled starts.
Rebuild consecutive day switches from the recorded
contingencies. The raw-data joins yielded 112 switches,
15 pairs, 14 correct previous-rule assignments and the
same +37.49 point mean difference.

The 488 matched items refer to **466 distinct filenames**
and 976 trial uses to **958 distinct starts**. There were
414 distinct names with an identifiable opening, sharing
320 opening indices. 377 names have a complete list. None
of these 466 names has its own reference spectrum. Use
the recording index as a proxy and the voice label as
a second, coarser control.

Run `python run.py` after 0469, 0478, 0498 and 0499 with
both call libraries present. The trial-level arrays stay
in the ignored data folder.

**What changed.** A new filename is a weak check against
memory for a sound. Preserve these overlap flags and the
cases where source information is missing.
