# 0522 · Can four room microphones hear a second bird?

**172 of 196** choices correct with both body sensors
removed from the score. The same rule got 7/9 and 8/9
in two continuous recordings. It passed the 75% target
in each set. Each choice gives two known vocal intervals
of similar duration and asks which contains two singers.

[Plan](PLAN.md) · [Scores](results.json) · [How the matches were made](../0520-hearing-both-voices/README.md)

### Listening from four places

Suppose one stationary source repeats a frequency. The
complex amplitudes at the microphones should point in
approximately the same direction in four-dimensional
space each time, even as the note gets louder and softer.
A second source in another place can change this pattern.

Remove the mean of each wall microphone and take Hann
frames of 512 samples every 128 samples. At each frequency
from 700 to 3,200 Hz form the 4 × 4 cross-product matrix
over complete frames. Sum all but its largest eigenvalue
and divide the total across bins by total power. The
larger unexplained fraction nominates the overlap. Mean
fractions on the selected data were .093 and .044. No
training. No sensor samples or singer labels enter this
calculation. At least three frames are required.

| Score | Continuous 1 | Continuous 2 | Selected pair |
|---|---:|---:|---:|
| Four microphones | 7/9 | 8/9 | 172/196 |
| First two only | 8/9 | 6/9 | 164/196 |
| First mic spectral entropy | 8/9 | 5/9 | 136/196 |
| First mic RMS | 4/9 | 6/9 | 94/196 |
| 256 samples | 7/9 | 7/9 | 168/196 |
| 1,024 samples | 8/9 | 6/9 | 175/196 |

The selected pair gave 165/186 with duration equal to
a sample, and 110/123 and 62/73 by the identity of the
lone singer. Grouped by day of the overlap the results
were 4/4, 50/56, 17/22, 28/30, 34/40, 16/17 and 23/27.
All single controls came from the first day. The first
four comparisons are within file. In continuous sound,
10/13 were correct where the two birds sang simultaneously
for at least a quarter of the combined interval and 5/5
where they shared less. No primary comparison was omitted.

### Limits

The same birds as the first continuous file recur on
other days in the larger sample. Microphone geometry is
shared. Location changes, reverberation, other noise,
harmonic structure and positions of the birds may all
affect the measure. An annotation gives the interval,
and there's always one known overlap among the two.
A field detector would need both boundaries and a way
to decide how much departure from a single source is
unusual. Very few of the tested continuous sounds had
two singers.

Run `python run.py` with the 0520 inputs and packages.
Tests include a single fixed pattern, a mixture, gain
and channel permutations, and the frame-length boundary.

**What changed.** Carry this spatial check forward to a
single-clip decision. Do not treat a large residual as
a count of voices.
