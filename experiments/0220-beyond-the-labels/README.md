# 0220 · Find rattles without using a name or a description

[Plan](PLAN.md) · [Accounting](counts.json) · [Results](results.json) · [Reproduction](../0228-hear-the-rattle/README.md)

The archive scan starts with 49,950 catalog recordings that have a
usable contributor and species listing. Exclude the prior observer
and annotation set (4,442 usable files), 573 exact decoded duplicates
and one short file. With a local decoder fallback, 44,934 files gave
366.3 hours of sound from at most five minutes each. The initial filter
allows a broad range of crow, raven, jackdaw, rook, jay and magpie
listings. The listed species need not have made the sound.

Use the 0215 detector without text or learned scores. The primary
selection requires ten pulses, strength at least 24 and relative gap
variation no higher than 8%. Retain the strongest eligible train per
recording. The two contributor halves are fixed by name hashes.

| Selection | Files | Contributors | Mean gap change |
|---|---:|---:|---:|
| Primary | 121 | 101 | +2.40 ms |
| First contributor half | 63 | 56 | +2.25 ms |
| Other half | 58 | 45 | +2.59 ms |
| Contributors outside the annotation set | 83 | 71 | +2.49 ms |
| Tighter strength and length | 24 | 20 | +4.05 ms |
| 0215 quality with ten pulses | 299 | 222 | +2.32 ms |
| Lower threshold with ten pulses | 662 | 454 | +1.87 ms |

The main change was from 64.27 to 66.67 ms (95% contributor interval
for the change 1.82–2.99). Neither the falling tone nor the isolated
click showed an excess after the train. Only 24 of 121 had a matching
species detection at the midpoint with confidence at least 0.3.
Unrelated animals or machines can produce regular trains. See the
blind audit and additional deduplication in 0222 and 0223.

**What changed.** Treat the 121 as candidates. Verify their shape and
check for the same signal hidden in other files.
