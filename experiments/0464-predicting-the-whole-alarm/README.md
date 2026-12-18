# 0464 · Can two edited calls predict the intact alarm?

**The combination badly overpredicted flight at three
elements.** It expected 16 of 24 New Holland honeyeaters
to take off. Six did. At 13 elements the prediction was
20 and the observation 19. The first element on its own
gave better predictions overall.

[Plan](PLAN.md) · [Results](results.json) ·
[When did the extra birds leave?](../0465-two-waves-of-flight/)

## Three kinds of playback

The study found that both element structure and number
affect the likelihood of flight. We test whether a simple
rule can combine those effects across experiments. The
outcome is **immediate flight to cover**. Each study had
12 different sets of sounds, each played to one female
and one male feeding on flowers. Treatment order varied
within experiment. The first study shares 13 listeners
with the second, 15 with the third, six with neither.
No listener fled to the other species' control in any of
the 72 trials. Exclude those trials from prediction.

| Source length | Intact, study 1 | First alone, study 2 | Repeated, study 3 | Combined prediction for intact |
|---|---:|---:|---:|---:|
| 1 | 8 | 6 | 5 | 6.1 |
| 3 | 6 | 11 | 13 | 16.4 |
| 8 | 13 | 10 | 11 | 14.5 |
| 13 | 19 | 16 | 14 | 19.7 |

Each observed cell has 24 trials. In study 2 the bird hears
only the first element of a call of the indicated length.
Study 3 repeats the fourth element of an eight-element call
the indicated number of times with 80 ms gaps.

## Predict the intact calls from the other experiments

For each test set, exclude its two listeners and all sets
with the same first three characters, a possible source
bird code. There are eight, nine and ten such codes in the
three studies, none paired with an identically named listener
in a trial. There are 19–22 training trials per length in
study 2 and 20–23 in study 3. Add half a success and half a
failure to each cell.

Let A be the study 2 flight fraction for a particular length.
Of the remaining 1−A, suppose a proportion take off on
repetition. Estimate this proportion as the increase over
one copy in study 3 divided by the fraction staying for
one copy. Floor it at zero. Add those flights to A.
This gives the last column, with a separate prediction for
each set. There is no fitting on study 1 for this rule.

| Method | Mean squared probability error on 96 alarm trials |
|---|---:|
| Study 2, first alone | .2281 |
| Study 3, repetitions | .2494 |
| Proposed combination | .2564 |
| Allow both chances without subtracting one copy | .2808 |
| Multiply odds using one copy as the reference | .2851 |
| Mean of both predictions | .2369 |
| Larger of the two | .2371 |
| Always .5 | .2500 |
| Fit on other intact sets with different source code | .2311 |

The combined prediction improved on first alone in six of
12 test sets and on repetitions alone in five. It failed
the target of improvement by .01 and wins in a majority
of sets against each. The last benchmark uses other intact
calls and shares neither test listeners nor source codes.
The small difference between it and first alone gives
little basis for choosing between those two.

Removing the test codes from either role gave .2605 for
the combination vs .2285 for first alone. Removing all
study 1 listeners from both edited experiments left just
9–11 and 8–9 training trials per length, giving .2937 vs
.2193. Leaving one edited set out in turn, the combination
lost to first alone by .020–.035. The corresponding
unrestricted difference was +.073 on short alarms and
−.017 on long alarms. Among male listeners it was +.059,
among females −.002. There is little independent support
for a sex difference or a special meaning of three notes.

## Order is a plausible contributor

Four of the six natural three-element flights were among
the six playbacks in the first two positions. Only one of
13 in positions four and five elicited flight. Three notes
were played late more often here than in the edited
experiments. Stimuli and cohorts also differ across studies.
The fourth element of a call can carry different information
from the first. Treating two independently measured effects
as separate opportunities to take off is a strong assumption.

Run `python run.py` with the local study workbook. Results
include observed flight counts by order and the response
and takeoff frames at each natural length.

**What changed.** Keep the isolated first element as a
forecast baseline. Check departure times and order before
using the excess flights on long alarms as a direct estimate
of what each extra element does.
