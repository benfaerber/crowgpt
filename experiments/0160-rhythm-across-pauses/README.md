# 0160 · Does opening tempo carry across pauses?

The immediately preceding opening provided little advantage over other
openings in the same file. Mean tempo across a run showed a small association.

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0172-rhythm-direction/README.md)

Rebuild the original 0138 isolated trains with at least two events
from both 0138 and 0141. Keep event index, starts, offsets, 6 dB
rising edges and spectral, level and quality summaries. The 0138 rule
requires at least 1.2 s of quiet on either side. This test requires at
least three trains of three or more events. Compare adjacent qualifying
trains with the mean of all distinct pairs in the same file, the expected
distance after shuffling. An intervening nonqualifying sound is possible.
Weight each recording equally within recordist and then average recordists.
Use 5,000 recordist bootstrap draws. For the main two-sided order test
independently shuffle each file 10,000 times.

| American Crow group | Files | Recordists | Adjacent vs shuffled absolute error | Reduction, 95% interval |
|---|---:|---:|---:|---:|
| Development | 378 | 191 | 91.6 vs 93.6 ms | 2.0 (−2.6 to 6.7) ms |
| Test | 528 | 232 | 96.0 vs 98.7 ms | 2.7 (−1.4 to 6.7) ms |

Test order p=.203. Using each run's mean interval gave a 3.3 ms
reduction (0.5 to 6.0). With no intervening detections, spectral affinity
at least .9 and mean levels within 4 dB, opening error fell by 9.9 ms.
That comparison also changes acoustic similarity relative to the
unrestricted reference. It cannot isolate recency.
The 0138 clean subset uses regularity, spectral similarity, strong
target evidence and at least 1.7 s flanks. It gave 3.3 ms (−1.6 to 7.9).

**What changed.** Keep recording context in forecast comparisons. A
previous train may describe conditions shared by the whole recording.
