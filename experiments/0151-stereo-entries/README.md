# 0151 · Can stereo position reveal replies at scale?

**The method preferentially misses overlaps.** It found possible changes
of source in American Crow recordings but cannot estimate reply rates.

[Plan](PLAN.md) · [Controls](controls.json) · [Development](part0.json) · [Test](part1.json) · [Direct timing study](../0150-when-does-the-partner-enter/README.md)

## Design

Use the same American Crow recording split as 0138. Keep stereo files with
at least five previously detected events. For each time-frequency bin,
encode channel level difference and real and imaginary cross power,
normalized by total energy. Look for two distinct recurring signatures in
eight bands around local peaks. Project bins onto their difference and
discard ambiguous energy. Require low median leakage into the opposite
stream. The full selection thresholds are in the plan and code.

Require three pulses in the first stream, two in the second and two
supporting anchor peaks in each. The reply must start after the second
onset and at most two seconds after the final offset. The selection
explicitly favors stable spatial contrast, regularity, separation and
a short delay. A moving bird, reflection or unrelated source can qualify.

## Controls

For 360 stereo solos from 0139 and the same 360 repeated after a pause,
zero passed as exchanges. Seven repeats produced two spatial signatures.
Use 299 first sequences with at least three notes. For each, draw a
different named individual with at least three notes, normalize each
clip to a common peak and mix the same two recordings at four offsets.
The same sources recur, so these are engineering checks. A recovery
requires one candidate, correct A count, every A onset and the first B
onset within 100 ms, and correct side of the endpoint.

| B relative to end | Original stereo | Artificially panned |
|---|---:|---:|
| −600 ms | 62/299 | 203/299 |
| −150 ms | 77/299 | 249/299 |
| +350 ms | 106/299 | 269/299 |
| +1100 ms | 106/299 | 269/299 |

Artificial panning uses each mono average with relative gains 1 and .35
on opposite channels. With natural stereo, 34 of the 96 returned cases
at −600 ms had a wrong count or mistimed onset. Even a low solo false
positive rate does not solve this problem. The control species is Hooded
Crow and the overlays have artificial background mixtures.

## Archive search

| Split | Files | Stereo and ≥5 events | Separated | Candidate exchanges |
|---|---:|---:|---:|---:|
| Development | 4,113 | 3,163 | 179 | 8 |
| Held out by recordist | 5,033 | 3,943 | 145 | 2 |

The two early development candidates show interleaved sounds. The first
has an earlier sound near the edge of the selected window. In the second,
several pulses merge. The two held-out cases leave no same-count comparison.
In one a regular train continues across a shift in stereo balance. A
moving source remains plausible. The other includes sharp transients and
a broad noisy patch and is within the 60 ms margin. Neither gives a
credible independent test. Some decodes logged MPEG resync warnings.
The scan completed for both splits.

## Reproduce

Use the existing 0138 and 0139 caches and the original local recordings.
Intermediate rows and the inspection sheet stay under data/experiments.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0151-stereo-entries
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$py" "$d/controls.py"
for half in 0 1; do
    "$py" "$d/spatial.py" "$half"
    "$py" "$d/run.py" "$half"
done
"$py" "$d/audit.py"
```

**What changed.** Keep spatial separation for finding cases to inspect.
Do not combine its counts with observer-described exchanges or use this
detector to infer that birds generally wait for each other.
