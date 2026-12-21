# 0248 · A second rattle is often present

**27 of 30** top-scoring windows that entirely missed an earlier
clear train showed another clear rattle-like train. In the separate
search of 177 American Crow entries rejected by the pulse filter,
84 peaks had clear trains. Seven had audio links. This leaves **77
candidate recordings** without a match in the duplicate screen.
[Plan](PLAN.md) · [Reading](marks.tsv) · [Checks](CHECK.md) ·
[Results](results.json) · [Search](../0229-archive-voices/README.md)

## One blind visual reading

Shuffle 451 three-second spectrograms on 29 sheets. One AI reader
could see each anonymous number, time ticks and spectrogram, with
a random coin reversing time. No file identity, selection category,
level, annotation or model output. Mark R for clearly compatible
repeated broadband pulses, P for a plausible, partly masked or
unusual train, X for incompatible and U for unreadable. Mark one
interval to about 0.1 s, flagging possible multiple trains. Use
0222's display colors and scale. A familiar pattern can recur.
The reading need not be independent of previous work. Reversal can
affect recognition. No expert verified the animal or behavior.

| Window | N | Clear | Possible | Incompatible | Unreadable |
|---|---:|---:|---:|---:|---:|
| Highest score, new leads | 177 | 84 | 80 | 13 | 0 |
| Same file comparisons | 158 | 30 | 36 | 91 | 1 |
| Highest, earlier clear files | 55 | 52 | 3 | 0 | 0 |
| Highest, earlier incompatible files | 32 | 2 | 5 | 25 | 0 |
| Centered on earlier clear train | 29 | 29 | 0 | 0 | 0 |

Exclude a centered window identical to the peak, leaving 29 of 30
drawn. All 29 intervals include the known midpoint within 50 ms.
In the earlier clear files 32 peaks missed the midpoint and 30 missed
the whole train. Among those 30, 27 read clear and three possible.
For the earlier incompatible files the corresponding counts are
one clear and five possible in 27 disjoint windows.

## Within files

Take the highest frozen 0213 score if above six with no 0220 pulse
candidate. The comparison is the nearest in broadband energy among
disjoint 0229 windows. The median absolute difference is 0.37 dB.
19 recordings have no alternative. In the 158 pairs, **72 vs 30**
had R. Weighting by contributor gives 45.1% vs 19.6%, difference
25.5 percentage points (95% interval 17.1–33.9). Of 143 contributors,
45 have a higher rate at the peak and five the opposite. None of
200,000 random contributor sign flips was as large (one sided,
p = .000005 with the observed pattern added). Use 20,000 bootstrap
draws of contributors. For R or P, 146 vs 66. U counts as no detection.

- Match within 1 dB, 121 pairs. Clear 49 vs 23. Equal-contributor
  difference 19.8 points (10.8–28.8).
- Contributors outside the training label pool, 107 pairs. Clear
  50 vs 24. Difference 23 points (13–33).
- Remove both endpoints of detected audio links, 152 pairs. Clear
  68 vs 29. Difference 24.6 points (16.7–32.6).

## Timing and overlap

Use the 0223 waveform procedure to find shared half-second excerpts
inside the first 300 s of 4,771 files, including prior material.
All 84 clear peak intervals recovered their own audio above .99.
Three linked to earlier recordings and four to another new entry.
Discard every linked reference in the conservative count. Shared
audio outside the search or with larger edits can remain.

After the visual read, search for simultaneous amplitude modulation
in 850–2,200 and 2,750–6,400 Hz, without passing in the time marks.
Use 0.32, 0.64 and 0.96 s windows and a 7–36 Hz search with at least
four cycles. The best window center hit the marked interval within
50 ms in **79 of 84** new clear peaks. Shuffling the measured centers
among clips would give 21.9 in expectation. All 61 marked single
trains were hit, including on reverse measurement. The median rate
was 21 Hz. The strength ranked R above X in .946 of pairs in the
new leads. Among the 27 disjoint clear peaks in earlier files, 26
time matches. The signal calculation and visual reader look for a
similar feature. This is an acoustic check of the interval, with
no independent verification of source or meaning.

Run `cards.py` to reconstruct the cards and key, then `overlap.py`,
`pulses.py` and `run.py` after 0229 in the representation BirdNET
environment. Limit BLAS to one thread. Marks are in displayed time.
The reader restores original time only after verifying both hashes.

**What changed.** Expand the timing sample beyond the highly regular
trains. A score peak far from one known rattle often points to
another one. Neither a file maximum nor a train count indicates the
number of social interactions.
