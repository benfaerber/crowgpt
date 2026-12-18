# 0452 · Give two listeners the same three sounds

**The timing of replies on a different day and to other call
types recovered 68.3% of assignments.** Two same-sex zebra
finches heard recordings of the same speaker. We are given
the two possible names. Can we match each bird to its series
of reply times? Chance is 50%. This [planned test](PLAN.md)
passed in an independent collection from the study that
suggested [the timing rule](../0415-which-bird-is-listening/).

## Keep the sound files fixed

The [0451 audit](../0451-new-finches/) matched all three
decoded waveforms per set across listeners. Use every pair
who heard a given set on day two. The presentation order can
differ. For each listener we pool **all the other call types**
from day one and use the 0415 profile of response times
between 100 and 800 ms. No playback or answer audio, call
type, social relationship or audience label enters the
distance calculation. Day-one and day-two audiences differ.

Compare the sum of distances from the profiles to the two
queries with the sum when the listener names are exchanged.
Take the smaller. There were **124 wins, 45 losses and 47
ties** in 216 comparisons. All the ties were due to missing
replies in this time window for one or both listeners. Give
each tie half. Average across stimulus sets within each
listener pair, across pairs of listeners within sex, then
across sexes. The 29 pairs of listeners share the same 12
birds and the 216 comparisons reuse many series.

Among all 720 reassignments of whole day-one couples, only
the actual correspondence reached the observed pooled score.
Reassigning each sex independently gave 222/518,400. As in
0451 this requires exchangeability of the corresponding
profiles. The coupled and independent references answer
different questions. The overlap of the experimental roles
prevents treating either as a randomized intervention.

## Which comparisons worked?

Last column counts the assignments among 720 at least as high.
Use this as a sensitivity analysis, without selecting the
best subset for the main result.

| Check | Listener pairs | Choices | Female | Male | Equal sexes | ≥ observed |
|---|---:|---:|---:|---:|---:|---:|
| All available choices | 29 | 216 | 64.7% | 71.8% | 68.3% | 1 |
| Drop the speaker from all references | 29 | 216 | 57.8% | 65.5% | 61.6% | 36 |
| Neither listener is the speaker’s mate | 19 | 88 | 58.5% | 79.1% | 68.8% | 2 |
| One listener is the mate | 23 | 128 | 64.3% | 71.0% | 67.7% | 3 |
| Both have same relationship category | 5 | 25 | 55.6% | 71.4% | 63.5% | 174 |
| No enrollment responses to mates | 29 | 216 | 62.4% | 61.3% | 61.8% | 30 |
| Median delay | 29 | 216 | 57.2% | 62.2% | 59.7% | 45 |
| Number of delays | 29 | 216 | 50.7% | 53.4% | 52.0% | 48 |
| Same query sample size within choice | 29 | 216 | 59.2% | 68.8% | 64.0% | 2 |
| At least one each | 28 | 169 | 70.6% | 74.5% | 72.6% | 1 |
| At least ten each | 26 | 123 | 80.5% | 72.7% | 76.6% | 5 |
| At least 25 each | 23 | 75 | 85.3% | 75.0% | 80.2% | 4 |
| At least 50 each | 17 | 35 | 77.4% | 66.3% | 71.9% | 11 |
| Use day two to predict day one | 29 | 218 | 62.4% | 56.0% | 59.2% | 59 |
| First 30 presentations only | 29 | 216 | 50.6% | 56.3% | 53.5% | 84 |
| Last 30 presentations only | 29 | 216 | 49.8% | 51.5% | 50.6% | 291 |
| One delay each | 29 | 216 | 51.9% | 56.2% | 54.0% | 10 |

Repeated measures matter. One delay each uses every cross-pair
of observed delays in the window, weighting the underlying
comparisons equally as above. First and last use additional
tables of presentations and keep the full day-one references.
The equal-size test draws without replacement up to the smaller
query count 100 times. Neither matching the number of replies
nor changing the required minimum holds listener composition
and uncertainty fixed at the same time.

Excluding earlier responses to this **speaker**, even in
different call types, weakened the result. Reversal also
weakened it. A bird may be recognizable partly through which
other birds it reacts to. The identical waveform test does not
remove a listener's different history with a caller, varying
sound levels at the bird, or the constraints of this small
experiment. A random pair of response times carries little
information here.

With the 0451 data, run `python run.py` for the
[results](results.json) or `python -m pytest -q` for the
assignment, matching and exclusion checks.

**What changed.** Use repeated responses to identical stimuli
to benchmark a listener model. Report performance when the
speaker also changes. A reliable single-answer listener
identifier remains out of reach.
