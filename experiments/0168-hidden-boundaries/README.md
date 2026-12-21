# 0168 · Which of two hidden intervals contained a break?

**The larger speedup picked the true break 70.8% of the time**
on the American Crow test recordists. This is an exploratory comparison
between matched candidates. It says little about the probability that a
given real-world pause marks an exchange.

[Plan](PLAN.md) · [Results](results.json) · [Fresh test](../0170-fresh-recordings/README.md) · [Reproduction](../0172-rhythm-direction/README.md)

Start with two consecutive isolated 4+ trains, with no intervening
detected event. Let k be the first train's count. Compare a sham break
after note k within a different train with at least k+2 calls from the
same file. Exclude the second train in the original pair. The gap and
its duration are unavailable to the score. Subtract the next interval
between starts from the previous interval. Give half credit for ties.
Average all controls for one break, then breaks per file and files per
recordist. Resample recordists 5,000 times. This rule follows 0162's
observed pattern. The previously used test partition is not pristine.

| Material | Breaks | Recordists | Accuracy and 95% interval |
|---|---:|---:|---:|
| Development | 238 | 68 | 71.7% (63.3–79.8%) |
| Test | 356 | 85 | 70.8% (62.7–78.2%) |
| Test, opening pace matched to 50 ms | 226 | 63 | 65.9% (56.3–75.0%) |
| Test, half-height clock | 356 | 85 | 69.2% (61.1–76.7%) |
| Common Raven | 155 | 44 | 73.8% (63.1–83.2%) |
| Trailing pulses, American Crow test | 742 | 181 | 65.5% (60.2–70.7%) |

The test had 857 comparisons in 161 files. The last interval alone
ranked at 59.8%, the new opening at 67.0%. Improvement over the latter
was uncertain (+3.8 points, −3.2 to +10.7). A separate rule classifying
each candidate as a break whenever the pace sped up gave 69.4% balanced
accuracy. Controls must be longer, which can itself influence pacing.
The trailing detector uses runs of four or more pulses at least 300 ms
apart with at most 10 dB variation and a 1.2 s split. It favors regular
separated sounds. No verification of the speaker is implied.

**What changed.** Use the hidden-gap test as a check on sequence timing.
Carry the fixed comparison to the untouched recordings in 0170.
