# 0260 · Does the timing effect travel to wild recordings?

**Yes.** Across 588 wild sequences the final two calls began 50.6 ms
farther apart than the first two. An extra 46.5 ms between sounds
accounts for most of it. The estimate is positive in both collections.

[Plan](PLAN.md) · [Results](results.json) ·
[Known individuals](../0257-first-and-last-notes/README.md)

## Wild sequences

The table covers 3,147 calls in 1,115 sequences from 1,109 named
files. Use the recording ID as a block. Identity in the wild is
uncertain. Of 434 block IDs, 12 span a date or collection change.
No millisecond timestamp recurs across files on a date and no full
rounded duration pattern repeats among sequences of three or more.
Some of the underlying recordings may be in our existing archive.

Assuming timestamps are onsets gives no negative gaps. Fifteen
gaps exceed 1 s. After the timing checks and a minimum of three
calls, the primary comparison has 588 files across 311 blocks
and 311 dates. There are no eligible same-file restarts.
The `birds` field in the shared analysis code counts blocks here.
Average over files in a block, then blocks. Intervals resample
blocks. Weighting by day gives the same estimate.

| Final pair minus opening pair | Change in ms | 95% interval |
|---|---:|---:|
| Time between starts | +50.6 | +39.1 to +62.2 |
| Time from one offset to the next onset | +46.5 | +35.7 to +57.4 |
| Length of the earlier sound in each pair | +4.1 | −1.1 to +9.6 |
| Length of last call versus first | +5.6 | −1.4 to +12.5 |

The mean interval grew from 797 to 848 ms. Of 311 blocks, 251 had
a positive change, 59 a negative change and one a tie. None of
250,000 random sign flips reached the observed mean (one-sided
p ≈ .000004 with the added observation). The two collections
gave +54.0 and +44.8 ms. Including long pauses gave +52.1 ms,
tightening to 750 ms gave +50.3 ms and limiting start intervals
to 1 s gave +48.6 ms. Treating timestamps as offsets or midpoints
gave +47.2 and +49.8 ms. In sequences of at least five, extra
slowing on the last step was +19.6 ms (−3.7 to +42.7).

## Cued production

The second table has 11,997 call lengths in 4,620 sequences from
three identified birds, without onset times or target numbers.
We cannot test the gap effect in this table. Mean call lengths in
four-call sequences illustrate the risk of pooling individual
patterns. These are realized counts including possible errors.

| Bird index | First | Second | Third | Fourth |
|---|---:|---:|---:|---:|
| 1 | 279 | 281 | 272 | 251 |
| 2 | 194 | 211 | 214 | 203 |
| 3 | 280 | 306 | 331 | 360 |

Run `workbooks.py` with openpyxl to validate the two local workbooks
and read the typed rows, then `run.py` in the same environment as
0257. The importer checks checksums, schema, dates, ordering fields,
cell types, row counts and exact round trips. The original study
already addresses duration and position. Our primary is start timing.

**What changed.** Expect the gap increase to travel across these
recordings. Separate timing from final call length. Test an
unseen next call before using the finding to anticipate an ending.
