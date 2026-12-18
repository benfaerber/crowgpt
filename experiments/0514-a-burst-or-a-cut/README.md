# 0514 · Does cutting the clip create the rise?

**The sound already had it.** On three matching examples
the continuous and short versions agreed closely in the
12–23 Hz band before, during and after the call. Across
200 examples the rise followed estimated call **onset**
more closely than clip center. Simple resampling had very
little effect. Strong nonlinear distortion could produce
a rise but usually failed to recreate the waveform.

[Plan](PLAN.md) · [Measurements](results.json) ·
[Waveform matching and timing](../0513-two-hundred-examples/README.md)

### Three direct checks

For each matched event take nine seconds of the long
recording, filter and compare the middle two seconds at
200 Hz to the same part of the short normalized version.
Both streams go through the same sequence of filters.
Correlations use signed samples. Outside excludes the
central bar. Ratio compares RMS at onset to flanks with
the 0512 log contrast, using the **same** estimated
mark for both files.

| Item | Waveform r | Outside | Long ratio | Short ratio |
|---|---:|---:|---:|---:|
| 53 | .9995 | .9993 | 1.714 | 1.713 |
| 55 | .9999 | .9999 | 1.572 | 1.577 |
| 29 | >.9999 | >.9999 | .519 | .516 |

These are just two sequences. The last shows a clear dip
in both versions. The continuous calculation pads each
side with three real seconds from the same recording.

### Timing

Each three-second file is centered on a call. Permute
duration labels **within deployment**, keeping all these
centers at 1.5 s and moving the estimated starts with
the durations. Compare the deployment-averaged log
contrast to 99,999 reassignments. The reported tail
count includes the true assignment. This tests a
duration-independent center effect, assuming labels
exchangeable. Length may also predict call type, movement
or selection.

| Timing | All 200 | 159 with deployment absent from long recordings |
|---|---:|---:|
| Estimated onset | **1.412** | **1.453** |
| Wrong lengths allowed, geometric mean | 1.240 | 1.265 |
| Tail / 100,000 | 38 | 90 |
| All at fixed center | 1.016 | 1.054 |
| Estimated end | 1.053 | 1.053 |
| Direct filter at 16 kHz | 1.408 | 1.445 |
| Extra reflected second each side | 1.411 | 1.451 |
| 100 ms windows in place of 140 ms | 1.466 | 1.508 |
| Exclude weakest tenth by band level | 1.330 | 1.375 |

Each shorter window loses one bin at either edge.
Omitting each site in turn gave 1.374–1.456 and omitting
one of 40 types gave 1.372–1.440. The direct full-rate
filter agreed closely in signed waveform on most examples
(median .99995 in the central two seconds). Item 53 was
an exception at .906. A synthetic tone test showed that
an abrupt edge can still affect the filter .5 s later.
This prompted the extra reflected-padding check.

### Try to manufacture the signal from higher frequencies

Apply a two-pass eighth-order high-pass at 120 Hz, then
normalize the peak to one. Recenter, scale, quantize to
16-bit PCM and repeat the normal 0511 filters. Also try
1.5× overdrive into hard clipping or a quadratic term
(+.1 times the squared signal, followed by rescaling).
These are stress tests, with no measurements of actual
distortion at the tag. Compare RMS with the real data
in the **same** onset window. The last column requires
at least half the actual RMS and waveform |r|>.7
somewhere within ±20 ms, measured over the central two
seconds. The last row uses the unscaled squared signal.

| Input after high-pass | Burst ratio | Median fraction of true level | Meets both / 200 |
|---|---:|---:|---:|
| Normal conversion | .917 | .00054 | 0 |
| Hard clipping | 1.847 | .127 | 1 |
| Quadratic | 2.399 | .688 | 1 |
| Squared waveform | 2.400 | 7.38 | 4 |

The matched clips rule out the cut as the entire explanation
for those events. The waveform checks cannot exclude other
forms of compression, power supply effects, wind, vibration
or movement of the bird. A magnitude peak alone cannot tell
these apart. A steep post hoc high-pass does not undo any
distortion already present in the original recording.

Run `python run.py` after 0513 with the same packages.

**What changed.** Keep the timing result. Reject the idea
that peak normalization by itself accounts for these levels.
Do not use the low band alone to assign a caller.
