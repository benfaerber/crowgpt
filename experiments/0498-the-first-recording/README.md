# 0498 · Which recording opens the sequence?

**The first index won 150 out of 150 searches.** Each
stimulus filename ends in twelve digits. Read as six
two-digit recording numbers, the **first** identifies
the opening sound in every file for which we have a
reference spectrogram. This gives a stronger test of
novelty than comparing the entire filename.

[Plan](PLAN.md) · [Results](results.json) ·
[First encounters](../0495-first-voice-in-a-reversal/)

## Test with sound

The three tables contain 196 × 350 spectral values for
each of the training files in the second finch task,
sometimes with zero padding. Use every adult recording
from the same voice label and call type. Compute spectra
from the stereo average at 44.1 kHz with an 843-sample
Gaussian window, 864-point transform and 44-sample stride.
Allow the window to decay past the end of the waveform.
Keep the first 196 frequency bins and up to 350 time
steps. Trim all-zero trailing columns on the reference.
Clip both log magnitude spectra to 60 dB below their
own maxima and pad with that floor. Maximize Pearson
correlation over shifts of up to ten frames in either
direction. Only after scoring use the indices to check
which recording won.

| Type | Matches | Random¹ | Lowest correlation | Median | Smallest lead |
|---|---:|---:|---:|---:|---:|
| DC | 40/40 | 5.6% | .939 | .967 | .088 |
| Te | 70/70 | 4.7% | .905 | .955 | .034 |
| Th | 40/40 | 6.9% | .944 | .965 | .032 |

¹ Choose uniformly among candidates, five to 47 per
speaker and type. All winners unique. With only the first
channel, 150/150. Second channel, 147/150. Closest
duration alone was informative, 79.8% with ties split,
97 unique winners. The later five positions matched
the acoustic winner only once, the sixth number in one
Th file repeating the first. This checks the start only.

## The scope of the overlap

| Stimuli in the four main phases | Filenames | Different first sounds | Different indices anywhere¹ | With repeats inside |
|---|---:|---:|---:|---:|
| Training | 150 | 119 | 345 | 10 |
| Remaining | 210 | 153 | 384 | 40 |
| Total | 360 | 272 | 729 | 50 |

¹ Including speaker and call type in the key. All 2,160
indices point to a single corresponding recording. The
150 matrix names exactly span the union of training files.
They cover 15 speaker × type groups, including groups shared
between tasks. There are no stored opening spectra for the
210 other names, so applying the convention there would
be an inference. Later indices are plausible components,
not acoustically verified. Similar sounds could occur even
between recordings with different indices. Nothing here
checks playback at the animal's ear.

## Reproduce

Use 0494's hash-checked archive and the adult call archive
in its local data folder. First run `python literal_spectra.py`
with h5py and NumPy. It reads literal numeric buffers and
names with an opcode parser and checks the two copies.
No study code or object loader runs. Then run `python run.py`
in the representation environment with SciPy and SoundFile.

**What changed.** Track first recordings and inferred
constituents in addition to files, especially when
checking whether a listener could have recognized an
old sound immediately.
