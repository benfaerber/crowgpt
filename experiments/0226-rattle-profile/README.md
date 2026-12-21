# 0226 · Two distinctive timing profiles

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0228-hear-the-rattle/README.md)

The pulse trains in recordings mentioning L.C. and Mave differ in
timing. **No device name spans both groups.** L.C. is mostly in one
place, Mave in another, and the ages and social settings differ.
Even the recorder notes can use a familiar sound to guess an identity.

| All qualifying examples | L.C. | Mave |
|---|---:|---:|
| Files / dates | 49 / 39 | 18 / 10 |
| Mean interior gap | 65.80 ms | 68.65 ms |
| Final gap minus the previous three | −3.14 ms | +1.88 ms |
| Clicks after / before | 20 / 2 of 34 | 3 / 1 of 17 |
| Falling template after / before | 21 / 1 of 34 | 8 / 1 of 17 |

Fit a linear timing classifier on development dates using interior,
early and late mean gaps, change in the final gap and number of
pulses. It ranked the two groups correctly in 143 of 147 cross-date
comparisons (97.3%) on the other 21 and seven dates. The 147 pairs
reuse those dates. Average interior spacing alone gave 94.6%.
Excluding files with uncertain or distant name attribution and those
mentioning a coo or click left 16 files on eight and six dates, with
93.8% ranking. A separate fit using the most common device for each
group separated all pairs from the remaining six and seven dates using
other devices. Perfect ranking in a small sample gives little assurance
about future recordings.

Group differences in tempo were known during design. This is exploratory
and cannot separate bird, device, age, situation or place. On only five
dates could the same name be compared with and without the detected
ending, too few to establish a within-bird association.

**What changed.** Report the timing profiles as properties of these
two sets of recordings. Withhold a claim of individual recognition.
