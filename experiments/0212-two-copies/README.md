# 0212 · One waveform can look like two synchronized callers

[Hear one position counted twice](http://127.0.0.1:8201/#double)

**In 10 of 573 controls the model traced a single fixed stereo image
on both sides for three successive starts.** There were seven affected
recordists. The input may contain more than one animal, but only one
stereo position exists by construction.

Use regular internally similar trains from 0160 and an alternative
set of isolated runs from 0197. Reproduce each as a single waveform
in both channels at a fixed gain ratio taken from the first note.
Use the direction examples from the other temporal half of the file
as in 0211. Count a double assignment when both streams have detected
starts within 100 ms of three successive input estimates.

| Event selection | Trains | Both sides in the original | Both sides at fixed position |
|---|---:|---:|---:|
| Regular and similar | 573 | 60 | 10 |
| Cleaner subset | 294 | 37 | 7 |
| Isolated by 0197 | 1,378 | 55 | 15 |

The selections overlap. The original recordings are not guaranteed
to have a single caller. The controls also remove natural phase
differences and distort the mix. The double assignments demonstrate
a failure mode without estimating how often it explains real cases.
On visual inspection several of the most simultaneous examples have
two sets of markers against a single visible harmonic stack. A few
staggered examples have visibly different spectral patterns.

Run `copies.py`, `run.py`, then `audit.py` after 0211.
[Design](PLAN.md) · [Full counts](results.json)

## Reproduce the partner study

From the repository root, using existing local material from 0138,
0139, 0150, 0151, 0160 and the later named-bird analyses, run

```sh
pipelines/representation/.venv-birdnet/bin/python experiments/0212-two-copies/reproduce.py
```

The Linux run recomputes 0196–0212 in order, checks each aggregate
JSON against its previous hash, and rebuilds the local listening
guide in the 0201 data directory. The one-time 0201 visual marks
are read as fixed data. All 32 aggregate files and the listening
guide reproduced byte for byte in verification.

**What changed.** Retain the detector for diagnostic and controlled
tests. Unverified acoustic directions cannot establish synchronized
calling or interruption. Seek independent markers of call structure.
