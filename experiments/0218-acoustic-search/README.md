# 0218 · Test on American Crow rattle labels

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0228-hear-the-rattle/README.md)

The pulse detector was developed on Hooded Crow audio. Apply it
unchanged to recordings with American Crow labels, requiring at least
200 ms of the marked second to overlap a detected train. The search
covers an extra four seconds on each side. Use the strongest train per
file. These labels trained 0213, so that learned predictor plays no
part here.

- A qualifying train overlapped 105 of 540 marked rattle seconds across
  43 of 174 files. It overlapped three of 1,929 seconds with other
  labels. The detector misses most marked seconds.
- **37 files by 35 contributors** had ten or more pulses. Interior gaps
  grew from 64.69 to 67.51 ms, a change of 2.83 ms (95% interval
  1.62–4.28, Holm p = 0.000090 across slowing, tone and click). Changes
  were +3.08 and +2.61 ms in the two contributor halves, and +2.86
  among one-crow labels only.
- The original falling template crossed threshold zero times on either
  side of 42 paired recordings. Its continuous score changed by −0.12
  (−0.87 to +0.62). The click contrast was also inconclusive.

There is evidence for similar timing in *selected* pulse trains. The
ending contrast could reflect the recordings, which birds and situations
were sampled, or the detector's narrow choice of pitches.

**What changed.** Prioritize timing as the transferable observation.
Test the sensitivity of the ending detector before comparing groups.
