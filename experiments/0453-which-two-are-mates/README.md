# 0453 · Match partners from the way they answered

Two female zebra finches each heard both of their mates'
recorded calls. Which pairing gives faster answers overall?
The assignment score reached **63.3%** in one group of four
and **70.8%** in the other. The [planned test](PLAN.md) required
70% in **both**. The strongest single group was male listeners
in the second quartet, who gave their mates quicker replies in
all seven complete comparisons.

## Hold the three files fixed for each speaker

Use the same study as [0451](../0451-new-finches/). For
listeners A and B with mates X and Y, compare mean time to
reply for AX plus BY against AY plus BX, separately for each
day and call type. Require identical playback files for X
across both listeners and likewise for Y. Additive differences
in speakers and listeners cancel. Every crossed pairing here
involves a familiar bird. We have two such quartets and the
same male and female birds exchange roles in the two tests.

| Listeners | Both mates heard | All four answered | Wins | Mean advantage per listener, ms | Type and day score |
|---|---:|---:|---:|---:|---:|
| Female, quartet 1 | 11 | 11 | 7 | 43.5 | 63.3% |
| Female, quartet 2 | 12 | 11 | 8 | 61.6 | 70.8% |
| Male, quartet 1 | 10 | 8 | 4 | 12.8 | 50.0% |
| Male, quartet 2 | 8 | 7 | 7 | 129.6 | 93.8% |

Positive milliseconds mean a faster answer to the mate, among
complete cases. Score missing latencies as a tie where the
series was played. Average types within day and then both
days equally. Time to answer covers 0–1.5 s. Taking medians
gave the same four assignment rates. Within the playback
block, the two mate series had lower summed order than their
alternatives in 1, 5, 4 and 3 comparisons respectively.
See the [individual comparisons](results.json). The order of
playback and social history may influence these outcomes.

## Give one listener three choices

This includes the other four birds, for a total of 12, across
two days. Ask which series was from its mate among mate,
familiar and unfamiliar. Require all three played for that
call type. Compare each delay mean to the other two and average
ranks across types to make one choice per bird-day. The
unfamiliar caller can change with call type, so this combines
**roles**. Without the series grouping it could not identify a
relationship. Split ties for first and give all three equal
rank if any of the three latencies is missing.

| Predictor | Female single type | Male single type | Female day | Male day |
|---|---:|---:|---:|---:|
| Faster mean answer | 53.2% | 43.5% | 69.4% | 44.4% |
| Faster median | 53.2% | 36.3% | 65.3% | 45.8% |
| More first answers at 100–500 ms | 55.0% | 43.8% | 83.3% | 58.3% |
| More first answers through 1.5 s | 46.3% | 42.0% | 62.5% | 62.5% |
| More reported calls | 49.3% | 39.3% | 54.2% | 58.3% |

There were 67 female and 56 male three-way comparisons.
Requiring a first answer to all three gave 31/53 and 22/49
correct on the mean latency rule. The early count found 10/12
female days and 7/12 male days outright. It found the mate both
days for four female and two male listeners. These are
secondary results following a published study of faster
responses to mates and multiple analyses on the same data.

Run `python run.py` with the data and environment from 0451.
The playback labels and waveforms are used to construct the
comparisons. Only counts or timings enter the corresponding
prediction.

**What changed.** The time window for counting a response
may matter more than averaging delays. Check presentation
order, amount of calling and how well an earlier assignment
carries to the other day before attributing a preference.
