# 0511 · Is the fast movement also in the microphone?

**The level carries over. The signed waveform does poorly.**
The 12–23 Hz microphone band is a candidate indicator of
onset-linked vibration in these tag recordings. This is
one matched hour and a measurement of this hardware.

[Plan](PLAN.md) · [Values by lag, axis, band and time](results.json)
· [Call duration](../0510-how-long-it-lasts/README.md)

### Same timing, different waveforms

Exclude both ends of the hour (30 s), every call and
uncertain mark with 5 s of padding, and one second on
each side of the half-hour split. Use the first half to
fit a linear map from signed 12–23 Hz sound at ±5 samples
(100 ms either side) to each signed 12–23 Hz movement
axis. Apply to the other half, then reverse direction.
Pool all axes for the first correlation. The study
descriptions disagree on the first two horizontal axis
names, so use column order here.

| Test half | All | Axis 1 | Axis 2 | Axis 3 | One minute shift, all |
|---|---:|---:|---:|---:|---:|
| Second | .064 | .023 | .082 | .059 | .001 |
| First | .164 | .045 | .186 | .168 | .003 |

Neither cleared .35. In flight, the pooled values were
.210 and .332, and in the other non-call time −.024 and
.136. Correlation by lag for the unmodeled microphone
and third axis, read left to right from −100 to +100 ms
in 20 ms steps, in hundredths (center in brackets).

```
second    +3   −3   +4   −4   −2  [+8]   −7    0   +5   −5   +3
first     +7  +10   −4  −13   +8 [+16]  −18   −6  +18   −4  −10
```

### Levels

Downsample sound in stages with polyphase filters, removing
the DC component. Use two-pass sixth-order bandpass filters
and 20 ms RMS. For signed comparisons, resample the 12–23 Hz
waveform to 50 Hz. For levels, compare log envelopes
clipped at the 1st and 99th percentiles with 12–23 Hz
acceleration magnitude. The 100 ms comparison uses RMS
over five frames. Exclude edges and ±5 s as above for the
first two columns, with no split at 30 minutes. The last
two columns repeat the 0509 timing rank and 0510 duration
ratio for these **sound** bands.

| Hz | Away, 20 ms | Away, 100 ms | During marks, 100 ms | Onset rank | Duration ratio |
|---|---:|---:|---:|---:|---:|
| 1–10 | .600 | .722 | .830 | 70% | 1.77 |
| **12–23** | **.705** | **.804** | **.872** | **87%** | 1.27 |
| 25–50 | .689 | .785 | .890 | 71% | .90 |
| 50–100 | .668 | .751 | .853 | 77% | 1.21 |
| 100–200 | .681 | .760 | .789 | 90% | 1.68 |
| 200–400 | .695 | .773 | .602 | 95% | 2.45 |
| 400–700 | .688 | .766 | .604 | 88% | 2.20 |
| 700–3,200 | .692 | .755 | .349 | 100% | 2.38 |

The sub-25 Hz signal is well below the nominal microphone
high-pass corner. It could reflect mechanical, environmental
or electronic effects. Of the bands tested, 12–23 Hz had the
strongest agreement away from marks (100 ms r=.601 in
marked flight and .775 otherwise). Its level peaked about
20–40 ms after onset in the median profile. The within-bout
duration result was weak (upper tail 13,591/100,000), unlike
the 100–200 Hz sound band (292).

### Checks

* No digital full-scale samples during the 110 marks or
  within 100 ms of their onsets. Outside the ±5 s regions
  and the edges there were 90 in 21 of 162,680 frames.
  Analog overloading remains possible.
* First and second differences of the raw acceleration
  produced onset ranks of 82% and 89%. A forward-only
  third-order high-pass above 12 Hz gave 83%. None had
  a stronger group similarity among 99,999 shifts. A
  two-way filter is unnecessary for the finding. The
  precise latency remains uncertain.
* Tests inject tones through both source sample rates,
  including a chunk boundary. A linear transfer test
  cannot rule out nonlinear distortion, wind, contact
  with feathers or aliasing in the original sensors.

Run `python run.py` after 0508 with the same packages.
No tags other than the paired one enter this measurement.

**What changed.** Try the **12–23 Hz microphone envelope**
on the other recordings. The result here cannot separate
vibration during vocal production from other motion.
