# 0518 · Heard across the room

Across two seven-minute zebra finch recordings, four room
microphones picked the same body sensor on **1,011 of
1,030** segments with no other confident transmitter mark
overlapping. That choice matched **1,008 labels**. During
overlap, the same rule matched only 18 of 27 unanimous
choices. A confident vote can still miss a second voice.

[Plan](PLAN.md) · [All counts](results.json) · [First test](../0517-which-channel-agrees/README.md)

### Two more recordings

Read all seven microphones and two radio channels at
24,414.0625 Hz. Map names by file metadata. Use the
marked segment bounds on the named transmitter, omitting
unsure marks. Keep 10 ms clear at the ends of each file.
The four wall microphones vote independently for whichever
body channel has the greater peak absolute Pearson
correlation within ±5 ms in the 700–3,200 Hz band. The
microphones hear much the same sound, so these votes
are correlated. The mean rule averages the four scores
before comparing. RMS compares the filtered body channels.

| Pair and channel | Eligible | All four agree | Also match |
|---|---:|---:|---:|
| 1 A | 412 | 402 | 400 |
| 1 B | 76 | 75 | 75 |
| 2 A | 70 | 68 | 68 |
| 2 B | 472 | 466 | 465 |

Both recordings cleared 90% with more than half retained.
The mean rule agreed on 485/488 and 541/542, compared
with 466/488 and 530/542 by RMS alone. Requiring all
seven microphones yielded 429/430 and 491/492 correct.
After shifting the microphones by one second, agreement
fell to 78/271 and 105/265 unanimous decisions. A shift
can put an unrelated segment, a repeat or silence in
the comparison. Two sensors can differ in bandwidth,
noise, gain and autocorrelation. The shifted vote need
not be fair. On consolidated labels with a named
transmitter the four-vote rule gave 473/475 and 534/535.

The files contain 36 additional transmitter marks that
overlap another bird's mark. Each side enters as its own
question and shares some audio with the other. The rule
matched 8/13 and 10/14 unanimous decisions. Those misses
could come from correctly detecting a louder partner.

A vocal segment may be a single syllable. Birds recur
hundreds of times. At least one bird occurs in the
earlier eight examples. Annotators used both transmitters
and microphones and the boundaries are supplied. These
are checks of agreement within two instrumented pairs.

Run `python run.py` with NumPy, SciPy, soundfile and h5py
and the 0395 annotation archive plus the two synchronized
recordings as `long1.h5` and `long2.h5` in its local input
folder. Keys and hashes are recorded in the local source
notes.

**What changed.** Use waveform agreement to flag the small
set of disagreements for review on these two recordings.
Retain both candidates during overlap.
