# 0451 · Timing identifies some listeners in another finch study

Across **12 new zebra finches**, the true listener ranked above
**62.9%** of same-sex alternatives when both the day and playback
call type changed. The [planned](PLAN.md) 65% target was missed.
Only two of 720 ways of matching the six pairs across days did
as well. Of 65 queries with measured replies, 22 came first
outright. Birds recur across queries.

## What changes between recordings?

A focal bird heard three other birds of the opposite sex in
separate series, its mate, a familiar and an unfamiliar bird.
There were 300 presentations per complete series using three
different recorded examples of one call type. Day one and two
had different pairs of accompanying birds. Each firing of the
loudspeaker potentially elicits a first response within 1.5 s.
The authors had already tested whether the birds responded
differently to mates. Here we identify **who is responding**.

Use each listener's second-day responses to one call type
as a query, pooling across speakers. On the first day take
all other call types to make each of six reference profiles
of the same sex. Repeat for every call type. No playback
waveform enters both sides of any comparison. No acoustic
measurement enters the timing score. The earlier
[0415](../0415-which-bird-is-listening/) procedure used a
quiet period which the published latencies here cannot check.
We keep its timing profile unchanged. Use 100–800 ms first
delays in 14 bins with 1, 2, 1 smoothing and reflected edges.
Compare square roots of the proportions by Euclidean distance.

| Query group | Correct first | Mean rank against a rival | At least 25 delays | Assignments at least as good |
|---|---:|---:|---:|---:|
| Female | 9/35 informative | 59.2% | 60.0% (30) | 46/720 |
| Male | 13/30 | 66.7% | 65.0% (27) | 25/720 |
| Equal sexes | 34.4% including ties | 62.9% | 62.5% | 2/720 |

One female had no presentations of one call type. That query
ties all six, receiving 1/6 for first and 1/2 against a rival.
Average over queries within listener, then listeners within
sex, then equally over sexes. Match each complete day-two pair
to a day-one pair. Permuting each sex independently instead gave
2,923/518,400 at least as high. These are conditional checks on
correspondence, with no randomization of which bird produced
which reply times. Shared partners and audiences could matter.

## Sensitivity

| Change | Female | Male | Pooled |
|---|---:|---:|---:|
| **Different day and type** | **59.2%** | **66.7%** | **62.9%** |
| Start at 150 ms | 58.6% | 62.7% | 60.6% |
| Start at 250 ms | 56.9% | 58.0% | 57.5% |
| 25 ms bins | 57.5% | 64.7% | 61.1% |
| 100 ms bins | 59.7% | 65.3% | 62.5% |
| Number of delays in window | 49.4% | 53.3% | 51.4% |
| Fraction of measured delays in window | 69.7% | 51.3% | 60.5% |
| Median in window | 59.2% | 59.3% | 59.3% |
| Same type across days | 63.1% | 62.0% | 62.5% |
| Reverse days, different type | 58.6% | 54.7% | 56.6% |
| Mate → other responses | 60.8% | 67.0% | 63.9% |
| Other → mate responses | 53.3% | 54.0% | 53.7% |

A familiar speaker can be someone's partner. Rival comparisons
are not guaranteed to use distinct speakers. A change in the
order or mix of exposures can matter. [0452](../0452-same-three-sounds/)
compares listeners to identical sets and can remove a speaker
from all references.

## Data checks

[Audit](audit.json) · [Results and individual errors](results.json)
· [Method](second_day.py). Run `python run.py` with the local
study files in the representation environment.

* All 383 played series agree on keys. Thirteen combinations
  were omitted. There are 26,206 first delays. Of 25 played
  series with no first delay in the table, 23 also report zero
  calls. The count table includes 39 fractional totals. Use
  those values only as reported counts in diagnostics.
* Each of 192 combinations of listener, speaker and type has
  three labeled waveforms. The 576 entries reduce to 189
  distinct decoded waveforms in 63 sets. No waveform is
  shared across types or speaker identities. Twenty-two
  other audio files lacked those labels and were excluded.
* First and last 30 supplementary tables are subsets of the
  full latencies after discarding 384 last-table values above
  1.5 s. Six first-table entries from one series differ on
  position within block. Use the full table, which agrees
  with the absolute playback order. The recorded latencies
  themselves agree throughout.

**What changed.** Retain the early 100–250 ms part of the
reply profile for further checks. The new sample gives no basis
for reliably naming an unknown bird from one playback.
