# 0350 · Is it still the same rook?

[Plan](PLAN.md) · [Scores and counts](results.json) · [Voice baseline](../0343-voice-check/README.md)

A large fraction of the apparent exchanges in 0343 came from giving
two names to the same bird. A second check raised the fraction of
real caller changes from **35% to 88%**. It retained just over half of
all real changes. Only **163 of the 367** retained combinations had
both names right.

| Colony | Real changes / all | Voice said different | Real among those | Passed check | Real among those | Both names right |
|---|---:|---:|---:|---:|---:|---:|
| A | 516 / 2,144 | 1,338 | 473 (35%) | 319 | 284 (89%) | 143 |
| B | 69 / 405 | 176 | 58 (33%) | 48 | 39 (81%) | 20 |
| Total | 585 / 2,549 | 1,514 | 531 (35%) | 367 | 323 (88%) | 163 |

Take any two recorded calls in the same file that began within one second
of each other. This can reuse a call or skip another one in between.
The observer supplied the boundaries and the answer key. We used the
same 6,816 separated, non-song calls and the same day-held-out voice
estimates as 0343. There was no attempt at detection in unmarked audio.

The new model asks only whether the source changed. We fit one model
per **other colony**, using that colony's labels for same or different.
It sees how the voice and duration changed, relative levels across the
microphones, and the change in arrival delays within each recorder pair.
It also gets each call's peak channel level. It never gets the time
between calls, names, pairing, location, clock time or notes. One
microphone would lose much of this information.

| Test colony | Sound AUC / AP | Microphones AUC / AP | Both AUC / AP | Train in same colony on other dates |
|---|---:|---:|---:|---:|
| A | .819 / .540 | .881 / .741 | .908 / .793 | .959 / .906 |
| B | .767 / .332 | .829 / .567 | .878 / .682 | .836 / .644 |

AUC is how often the model scores a true change above a repeat. AP is
average precision across thresholds. At the fixed threshold of 0.5,
the new model alone kept 296 real changes and 61 repeats in A, 46 and
39 in B. It caught 82/157 and 13/18 changes between mates, against
214/359 and 33/51 between other birds. Partners close together could
become hard to localize, so the filtered sample can be biased.

## Did the check do its job?

Requiring both a change of estimated identity and a check score of at
least 0.5 cut the false fraction by more than half and kept 60% and 67%
of the correct voice switches. Both pass the planned rule on these
samples. A follow-up redrew whole dates 10,000 times with predictions
fixed. The middle 95% for precision after checking was 86–95% in A
and 75–92% in B. For retention it was 47–74% and 52–79%. Ten and eight
test dates with repeated individuals give limited precision.

Using those switches to rebuild the 0340 timing graph, a mate ranked
above a rival of the mate's sex 81.5% of the time in A and 70.8% in B
(78.8% pooled by focal bird, up from 74.3% before filtering). First among
all candidates was a mate for 7 of 16 birds, up from 6. Deleting a date
at a time gave ranks of 75–84% in A and 40–100% in B. Keeping the
observer's names on combinations passing the check gave 80.1% and
91.7%. Enrolling also on closely spaced calls from other dates gave
82.2% and 41.7%. There is little stability in the smaller colony.

## Reproduce

Run 0343 first. From the repository root, run

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0350-repeat-or-switch
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
```

Scores under `subsets` count selected, total, real, and real selected.
The check uses the combined model. The two named-call estimates and the
extra date intervals are follow-ups. The weak performance of simple
identity assignment was known before the plan was written.

**What changed.** Use a separate change-of-source check on multi-channel
clips when screening for interactions. Preserve the uncertainty in both
names. The filter alone is too selective to estimate exchange rates.
