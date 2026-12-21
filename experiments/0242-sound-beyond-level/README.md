# 0242 · Why the juvenile classifier failed on video

**One feature distorted the rankings. Removing it left little signal
in this model on video.** Broader training on ordinary calls and
background sounds was more useful. A second test is specified in
[LOCK.md](LOCK.md).
[Plan](PLAN.md) · [Results](results.json) ·
[Reverse direction](../0243-learn-from-gestures/README.md)

## A failure of scaling

The 0237 fit divided every feature by its training standard deviation.
BirdNET feature 437 (zero based) had a mean of 0.0000043 and a
standard deviation of 0.0000734 across the 294 loud juvenile patches.
The 0238 comparison periods reached 12,874 of those deviations.
In roughly 39% of inactive D windows the absolute contribution from
this one component exceeded the rest of the score combined. In C
comparisons it did so 54% of the time. This is a distribution shift,
and component 437 has no established biological meaning.

Subtracting this term from the frozen score moved mean within-video
rank from .382 to .494. Its pre-contact versus contact difference
in 0240 fell from 1.58 to 0.24. Unit-length feature vectors retained
.983 same-bird same-day rank on the marked juveniles while avoiding
the division by individual feature deviations. They still transferred
poorly to the video.

## Other American Crow audio

Use the strongest 450 ms inside each reviewed second, on a 50 ms
grid, with the same 0237 taper, scaling and repetition. Include
explicitly reviewed background examples. Of 3,162 annotations, exclude
343 on 0110 training recordings by source and reference, 36 unavailable
or other species, seven conflicting zero counts and 15 too short to
decode. No additional 0236 records overlapped by ID. The 2,761 remaining
patches span 1,393 recording IDs. Eleven duplicate patches came from
one repeated non-begging recording. They remain in training and cannot
contribute to the mixed-label file test. The source labels can depend
on what the reviewer heard.

| Acoustic training | All calls | Within 15 mixed files | Begging vs background |
|---|---:|---:|---:|
| Original 0110 | .831 | .747 | .869 |
| 0237 | .687 | .626 | .298 |
| 0237 minus feature 437 | .737 | .637 | .620 |
| Juveniles, unit vectors | .782 | .604 | .691 |
| All marked birds, unit vectors | .829 | .637 | .700 |
| Level | .531 | .562 | .798 |

There are 194 begging, 2,030 other calling and 537 background
examples. Entries are pairwise ranks, with half credit for ties.
The middle column weights recordists equally. Only four files
still have both classes within 1 dB.

## Changing the training examples

Train balanced logistic models with C = 2 on unit-length embeddings.
The reviewed model contrasts begging to every other reviewed second.
The any-crow model contrasts any crow with explicitly reviewed
background. The two visual models average differences of normalized
embeddings between D and comparison windows, first per video, then
per uploader. Project onto the resulting unit vector. Leave the
test uploader out for the following development comparisons.

| Training | D rank | D within 1 dB | D groups higher within 1 dB | Winter above 0 |
|---|---:|---:|---:|---:|
| 0110 | .717 | .545 | 7/17 | 10.50% |
| 0237 | .382 | .418 | 6/17 | 40.25% |
| 0237 minus 437 | .494 | .430 | 6/17 | 27.25% |
| Juveniles, unit vectors | .576 | .434 | 7/17 | 5.00% |
| All marked birds, unit vectors | .595 | .454 | 6/17 | 7.75% |
| Reviewed | .799 | .609 | 12/17 | 4.25% |
| Reviewed, calls only | .787 | .596 | 11/17 | 3.75% |
| Any crow | .788 | .581 | 11/17 | 62.00% |
| Visual | .797 | .551 | 10/17 | — |
| Visual, matched training | .717 | .644 | 14/17 | — |

For winter take one maximum-energy patch in the first 30 seconds
of each of 400 November–February recordings in the 0111 draw.
Zero has different meanings across models. The any-crow positive
rate is a measure of crow activity. No calendar label establishes
what an individual bird did. The reviewed model scored above zero
on 14% of the 400 summer examples. On the 0237 within-juvenile
same-day comparisons its rank was .785. It won 7/8 comparisons
on the 0142 matched Hooded Crow set.

Run `reviewed.py`, `seasons.py` and `run.py` in the BirdNET
environment after 0236–0239. The pre-existing 0111 seasonal draw
and 0142 features are inputs. One BLAS thread is sufficient.

**What changed.** Retire per-feature standardization for these
small-sample transfers. Freeze the reviewed-seconds model as the
primary equal-level check on unseen 0241 video. No live classifier
was replaced.
