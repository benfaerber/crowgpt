# 0228 · Hear the rattle

[Listen on this computer](http://127.0.0.1:8228/#sequence) · [Try the timing edits](http://127.0.0.1:8228/#timing) · [Checks](results.json)

Eight labelled excerpts include the pulse train, glide and click,
an unmentioned low sound, a rattle that speeds up, an American Crow
rattle, a missed ending and overlapping sounds. The timing experiment
uses the central eight 42 ms slices from the first example. The
edited versions replay the same pieces with even spacing or the
first of 12 irregular placements used by 0221. The score for
irregular timing averages all 12. All excerpts include attribution,
source and license. The guide runs without network access and
collects no responses. The source recordings, derived sound, rendered
spectrograms and attribution are held together locally.

From the repository root, after the 0227 run, rebuild and listen with

```sh
pipelines/representation/.venv-birdnet/bin/python experiments/0228-hear-the-rattle/media.py
pipelines/representation/.venv-birdnet/bin/python experiments/0228-hear-the-rattle/run.py
python3 -m http.server 8228 --bind 127.0.0.1 --directory data/experiments/0228-hear-the-rattle/report
```

Alternatively open the generated index.html directly in a browser.
Automated media checks cover 30 audio streams, 147 natural pulse marks
and the duration and span of the edits. A local Firefox run exercised
38 playback choices including ending replay, seeking, speed, navigation
and ten screen widths from 320 to 1,064 px. An initial narrow layout
clipped the end of the spectrogram. The corrected version passed.

## Reproduce 0213–0228

Use the original local corpus, 0109 segment vectors, 0139 audio and
features, and the preceding 0173 timing datasets. Use the project's
BirdNET Python environment, FFmpeg and a DejaVu Sans font on Linux.

```sh
pipelines/representation/.venv-birdnet/bin/python experiments/0228-hear-the-rattle/reproduce.py
```

This recomputes the reports and compares all 18 aggregate JSON files
to their previous hashes. The 0213 vectors and 0220 pulse search can
resume from local caches. Reuse only with unchanged audio and labels.
The 0222 marks are frozen. A regenerated order must agree with the
local key. All other per-recording products are in the corresponding
data/experiments directories.

Except where noted, mean differences first average within a recording
date for the single observer and within a contributor elsewhere.
The fields called days in these shared calculations mean independent
weighting groups, including contributors. A 95% interval uses random
exponential weights on groups. The directional sign test flips group
differences, enumerating at most 18 nonzero values and otherwise using
199,999 random draws plus the observed result. The smallest reported
Monte Carlo tail for this procedure is 0.000005. Experiments 0213 and
0224 use their own ranking and forecasting procedures. Dates can
contain the same animals. These intervals do not describe variation
among randomly sampled crow populations.

**What changed.** Keep the measurements audible alongside examples
that make the limits of the detectors clear.
