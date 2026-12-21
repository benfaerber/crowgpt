# 0241 · Sound during visible requests in a second set of videos

**The score trained on reviewed seconds rose during directed displays
even after matching sound level.** The average rank was .617 on 26
uploader groups (95% bootstrap interval .544–.691). This was the
[locked test](../0242-sound-beyond-level/LOCK.md). The earlier
within-juvenile classifier failed again. The evidence is for an
association with visible behavior. Neither the caller nor a message
to the receiver can be established here.

[Screening plan](PLAN.md) · [Silent tally](silent.json) · [Marks](marks.tsv) ·
[Audio results](results.json) · [Reverse training](../0245-second-gesture-model/README.md)

## Review before scoring

Remove every uploader in the first 231-clip screen. Use only visual
information and caption hints. Fit a classifier of marked display
versus inactive frames from the earlier review using scene and bird
crop embeddings. Combine it with motion, number and size of detected
birds, visual similarity to text descriptions and caption indicators.
3,865 clips remained after minimum size and frame criteria. Select 500
in random presentation order from 397 uploaders, with at most four
per uploader. There is no soundtrack selection beyond availability.

One AI reader viewed seven silent frames per clip and selected 168
for closer inspection. Read up to 18 seconds at two frames per second
with [127 extra sheets](extra.tsv) for clarity or coverage. The union
covers about 3,050 seconds. Use the [same reading rules](../0238-silent-solicitation/RULES.md)
as before. Times have about a quarter second of uncertainty, sometimes
more. No assertion of taxon, age, hunger, kinship or food delivery.
Some clips are captioned or show more than two individuals.

| Behavior | Clips | Active time (s) | Comparison (s) | Paired visual marks |
|---|---:|---:|---:|---:|
| D, directed display | 34 | 262.51 | 221.44 | 33 |
| P, plausible or ambiguous | 37 | 143.47 | 265.74 | 33 |
| C, other visible behavior | 77 | 0 | 1,041.54 | 0 |
| H, human interaction or nestling | 9 | 50.92 | 41.36 | 8 |
| X, excluded | 11 | 0 | 0 | 0 |

32 possible repeats were skipped at first review. A second check
compared up to 32 scene vectors per clip to all prior strips and
other selected clips. Visual comparison of high similarities caught
a street sequence already in 0238 and a repeated picnic scene. Rows
436 and 468 were excluded before locking. Similar birdbath shots
were from separate times, with one uploader. A shared blank frame
can give a perfect match. Re-uploads may still slip through. One X
clip lacked the final frame. The hash in `silent.json` and the
screen signature are checked on every join. Some clips had appeared
in older studies of other behaviors. No uploader overlaps 0238.

## Three preselected tests

Apply the [0239 procedure](../0239-voice-and-gesture/PLAN.md) without
changing either model. Five of the 157 soundtracks were missing or
constant, including two paired D clips. One D clip had insufficient
inactive time. The 31 paired clips cover 30 uploader groups and
contribute 1,742 active and 1,564 inactive, overlapping 450 ms patches.
Average differences and ranks per clip, then per uploader. Half
credit for ties. Compare mean score differences using 250,000 one-
sided random sign flips with the observed assignment added, and
bootstrap uploader groups 20,000 times. Holm adjustment applies to
the two original tests. Level is descriptive.

| Full D comparison | Groups higher | Rank | 95% rank interval | Adjusted p |
|---|---:|---:|---:|---:|
| 0110 archive | 26/30 | .734 | .673–.790 | .000008 |
| 0237 juvenile | 4/30 | .305 | .247–.366 | 1 |
| 500–4,500 Hz level | 28/30 | .825 | .768–.879 | — |
| 0242 reviewed seconds | 30/30 | .826 | .776–.873 | — |

For the separate 0242 test, use every pair within 1 dB in that band,
with at least four distinct patches on each side in a clip. **27 clips
from 26 uploader groups** survive. The mean score difference was
+0.475 (95% interval +0.177 to +0.811), planned one-sided p = .00253.
Omitting one uploader at a time gives +0.377 to +0.534. Just 17 of 26
means were positive (exact one-sided sign p = .084). The larger effects
drove the mean. Scores have no calibrated probability interpretation.

| Comparison | Groups | Reviewed rank | Level rank |
|---|---:|---:|---:|
| Matched within 1 dB | 26 | .617 | .534 |
| 0.5 dB | 24 | .602 | .524 |
| 0.25 dB | 23 | .606 | .523 |
| Both birds in comparison | 19 | .633 | .508 |
| Timing and dynamic range screen | 23 | .616 | .529 |
| Withhold extra 250 ms near boundaries | 14 | .582 | .559 |
| No earlier study sheets | 13 | .631 | .533 |
| No contact anywhere in clip marks | 8 | .564 | .512 |
| P instead of D | 21 | .478 | .527 |

The last six rows use 1 dB. Mean residual difference in level is
+0.035 dB. The rank advantage over level is .083 with interval
−.010 to .173. The planned p tests a rise in the score conditional
on matching. It does **not** test that the score beats level. The
generic any-crow detector ranks .560, with a paired rank advantage
of .057 (.005–.110) for the reviewed model. The model trained against
calls alone ranks .628. These latter comparisons are exploratory.
Matching volume cannot control source distance, competing birds,
background, wing noise, recording gain or the presence of any call.

The unchanged 0110 rank falls to .533 after matching. Two D clips
have a stream offset over 100 ms. None has a duration error over
250 ms. The full reviewed contrast peaks at zero shift and exceeds
all 20,000 circular shifts. Local circular shifts need not be equally
likely, so this is a timing diagnostic.

## Contact

49 approximate contact marks among D. For the reviewed model,
pre-contact versus contact rank .387 on 41 events from 23 groups.
Restricting to approaches during a marked display gives .507 on 15
groups. Comparing display starts with and without contact coming in
0.75–2.25 s gives .750 across only four groups (5 vs 8 starts).
Only two groups pass the stricter coverage test. This comparison
cannot resolve the earlier suggestion of a quieter start before
contact. The original 0237 pre-contact test also failed to replicate
(rank .547, adjusted p .908). No forecast. In `locked_0242.contact` the reused 0240 column
`new` is the reviewed model. In `contact_0240` it remains 0237.

## Reproduce

Use the representation BirdNET environment with one BLAS thread after
0238–0243. Run `visual.py`, `sheets2.py`, `sheets2.py inspect` and
`duplicates.py` to reconstruct the screen and timing records.
`sheets2.py` also accepts comma-joined rows from `extra.tsv`.
Run `replicate.py` to validate the fixed marks, `replicate.py scan`
to cache the sound excerpts and `run.py` to evaluate. Review sheets,
identifiers, sound and scores by file stay in the local data directory.

**What changed.** Use the reviewed sound score for finding possible
displays. Retain a generic vocal activity comparison and require tests
on other calls and independently screened videos before interpreting
any individual detection.
