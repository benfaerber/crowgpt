# 0466 · Several calls without knowing which belong together

**On these recordings, the next few marked calls help
distinguish returning from newly heard nests.** The returning
nest received a higher score **67.9%** of the time compared
with 59.7% from one call. A threshold for accepting a name
still gave only nine correct identifications out of 23
accepted. Most groups had no other bird identified in them.
That remarkable purity depends on how the data were collected.

[Plan](PLAN.md) · [Results](results.json) ·
[Single calls](../0443-new-or-returning/) ·
[Which changes went unmarked?](../0467-hidden-speaker-changes/)

## No query names to group the calls

Use 1,769 marked calls from 19 stereo recordings of wild
rooks, including **473 without nest labels**. On each day
after the first in that site, fit 0442's model using the
named calls on earlier days. We predict at every mark using
only the current call and up to four following calls in that
file. Stop when two adjacent starts would be over two seconds
apart or the span between first and last start would exceed
six seconds. A decision can require waiting for another call.

Use the median of the largest class probabilities to rank
confidence, and the class with highest **average** probability
to select a name. The highest-scoring class can change from
one call to the next. Only after predicting, use the first
named call per nest per day as the evaluation anchor to
compare exactly the same cases as 0443. We verified exact
agreement of ranks, permutation tails and decisions for
single calls.

| First marked calls | Site A | Site B |
|---|---:|---:|
| Returning / new cases | 38 / 34 | 9 / 7 |
| Cases with at least one following call in group | 40 | 7 |
| Total additions | 85 | 18 |
| Same nest / different / unknown | 81 / 1 / 3 | 18 / 0 / 0 |
| Correct name among returning cases | 13 / 38 | 4 / 9 |
| Returning cases accepted at .5 | 12 | 4 |
| Of these, correct names | 6 | 3 |
| New nests accepted in error | 5 | 2 |

Of the 1,084 named marks on query days, 464 admitted at
least one more call. Among their 910 additions counting
repeated use, 871 were the same nest, nine a different
nest and 30 unnamed. Observers sometimes followed a single
nest, selecting clear examples.

## Which first mark came from a returning nest?

Compare every returning and new nest on the same day. Give
half credit to ties. Weight days equally in each site, then
sites equally. Ten days in A carry the same total weight
as the one day in B.

| Ranking score | A | B | Mean |
|---|---:|---:|---:|
| First only | 52.8% | 66.7% | 59.7% |
| Up to five, median | 61.1% | 74.6% | 67.9% |
| Up to three | 57.8% | 76.2% | 67.0% |
| Up to ten | 61.1% | 74.6% | 67.9% |
| Gap .5 s, span 1.5 s | 52.8% | 66.7% | 59.7% |
| Gap 5 s, span 15 s | 61.4% | 63.5% | 62.5% |
| Up to five anywhere later in recording | 71.7% | 65.1% | 68.4% |
| Random other calls from that day | 66.1% | 49.2% | 57.6% |
| Informed, first five from the same nest that day | 67.0% | 66.7% | 66.8% |
| Mean of maxima | 64.6% | 73.0% | 68.8% |
| Maximum of means | 70.7% | 65.1% | 67.9% |
| Group size | 60.5% | 61.1% | 60.8% |
| Time span | 62.3% | 58.7% | 60.5% |
| Duration classifier | 30.6% | 54.8% | 42.7% |
| Level and channel | 47.6% | 57.1% | 52.4% |
| Unmarked background | 60.0% | 42.9% | 51.5% |

The random control maintains group size for each anchor with
one fixed draw of other calls. The combined primary ordering
met its targets, with 401/20,000 same-day status shuffles
reaching or beating the score, including the original. For
A alone the tail was .110, for B .057. For the **gain**
over the first-call comparison the combined tail was .0577,
an exchangeability check using the same label shuffles.
The data also suggested grouping in the first place. Size
and span alone are suggestive and some of the same nests
are scored on multiple days.

Run `python unnamed.py` then `python run.py` with 0442
and 0443 complete and the local recordings.

**What changed.** A short look ahead is worth checking on
a more completely annotated recording. Do not use these
confidence scores to populate a list of identified birds.
