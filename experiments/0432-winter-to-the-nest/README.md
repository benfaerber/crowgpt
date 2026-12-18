# 0432 · Can a winter voice identify a female at the nest?

**The test failed.** A winter classifier gave the right female a
higher score than another female from her colony in **56.9%** of
comparisons, weighting each bird equally. It did much better on
a two-call assignment in colony B, and barely above chance in A.
The original nest study established individuality within a call
type. This asks whether a previous season of more general calls
would suffice for enrollment.

[Plan](PLAN.md) · [Table audit](audit.json) ·
[Audio checks](alignment.json) · [Scores by bird and model](results.json)

## What was shared?

The nest table has 3,417 annotations. We used all 710 from
captive birds in 14 recordings, with one spelling correction
in B. The broader collection from 0340 overlaps on **seven
recordings**. All seven have different encoded sizes but identical
sample checksums. Decoding the local files confirmed those
checksums. We matched 356 marks by time alone with no competing
matches. Both boundaries agree exactly on 255, and the largest
start and end differences are 40 and 101 ms, rounded up.

**Six caller labels disagree** across collections (three per
colony). We kept the nest labels for the main comparison. The
rest of the nest test comes from seven additional recordings,
including three the following year, all three of a single
female in A. We check these sources separately.

January and February provide ten recordings on nine dates.
Twelve later dates provide the nest calls. No dates, recordings
or extracted waveform digests occur on both sides. In all
24 files mean sound level is highest at the marked position
versus ±250 and ±500 ms, where all five positions fit. We
verified all 814 winter clips against 0343 features and excluded
48 from a female with no nesting examples in this study.

## What the model hears

Train the [0343 model](../0343-voice-check/README.md) separately
in each colony. Use the strongest channel, relative spectral
levels and a pretrained sound embedding. Enrollment calls meet
0343's 50 ms separation and duration limits. Omit observer notes
suggesting nest or begging context. Winter voices can still
contain similar calls. Nest marks supply the test boundaries.

| Colony and bird | Winter | Correct first / test | Ahead of a rival |
|---|---:|---:|---:|
| A0 | 156 | 46 / 65 | 89.8% |
| A1 | 103 | 1 / 68 | 29.4% |
| A2 | 95 | 5 / 85 | 39.8% |
| A3 | 60 | 0 / 65 | 10.8% |
| A4 | 77 | 3 / 9 | 77.8% |
| A5 | 67 | 18 / 194 | 53.5% |
| B0 | 74 | 12 / 58 | 58.0% |
| B1 | 44 | 50 / 51 | 99.3% |
| B2 | 49 | 5 / 54 | 17.3% |
| B3 | 41 | 50 / 61 | 92.9% |

The first choice is right on **190 of 710** calls (26.8%) or
33.1% equally weighting birds. Random first would average
20.0% by bird. Among all 6! × 4! assignments connecting the
winter and nesting identities, 1,672 of 17,280 equal or exceed the
observed mean rank (.0968). The plan required ≥70%, p ≤.05
and above half in both colonies. The reference assumes labels
are exchangeable among the females within each colony.

| Information | A rank | B rank | Equal bird overall |
|---|---:|---:|---:|
| Both sound features | 50.2% | 66.9% | 56.9% |
| Duration | 53.2% | 57.4% | 54.8% |
| Levels and microphone | 62.5% | 35.4% | 51.7% |
| Nearby unmarked sound | 42.6% | 48.2% | 44.9% |
| Spectrum alone | 45.6% | 59.8% | 51.3% |
| Embedding alone | 57.4% | 71.2% | 63.0% |
| Always microphone one | 43.2% | 70.1% | 54.0% |
| Central 200 ms only | 55.6% | 63.8% | 58.9% |
| One-second isolation in winter | 54.8% | 59.7% | 56.8% |
| Keep the extra female as a competitor | 56.7% | 66.9% | 60.8% |
| Omit the six disputes | 50.3% | 67.1% | 57.0% |
| Omit following year | 49.5% | 66.9% | 57.2% |
| Shared files only | 49.5% | 49.1% | 49.4% |
| Other files only | 53.5% | 68.5% | 65.5% |

These checks change the questions and sometimes the denominator.
Central crops retain 708 test calls. One-second isolation retains
139 and 90 winter examples. The extra female is never assigned
to a test bird, so the shuffled expectation becomes 53.2%.
The shared files have five test females in A and three in B,
the other files one in A and four in B. Gaps can contain other
calls. No one sensitivity result replaces the planned test.

## What if there are two different voices?

Apply the [0431 rule](../0431-two-calls-two-birds/README.md).
Given the two names and two calls, assign the bird with the
larger relative score to that call. A fixed bias for one bird
cancels. Weight pairs of females equally within colony.

| Two-call assignment | A, 15 pairs | B, 6 pairs |
|---|---:|---:|
| Sound | 52.6% | **89.4%** |
| Duration | 53.9% | 68.5% |
| Sound with durations within 5 ms | 49.3% | 83.1% |
| Sound with durations within 20 ms | 48.2% | 84.5% |
| Label assignments as high, sound | 290 / 720 | 1 / 24 |

Requiring a one-to-one mapping of whole groups of calls to
winter voices gives **2/6** names in A, **4/4** in B. Those
answers require a grouping supplied by the observer. The two
colonies have markedly different performance and only four
identities support B. Site, distance, year, call type and how
observers identified a caller can all contribute.

With the previous study inputs and the 14 recordings available
locally, use the BirdNET environment and run `python prepare.py`
then `python run.py`. The files from 0343 must already be built.
The local source and verification details are in the
[provenance record](../../data/research/outside-nest-calls/ORIGIN.md).

## What changed

Keep the between-season task as a failure. The contrast between
single-call and joint matching in B motivates a check on one
particularly important exchange in [0434](../0434-two-nesting-females/README.md).
A classifier can distinguish two sets of sounds while still
putting the wrong name on most calls of one bird.
