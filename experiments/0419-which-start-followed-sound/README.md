# 0419 · Can the bird's own history tell us which start followed sound?

It helps little in this test. **61.39%** with the listener's
own older delay profile, **60.85%** with the mean profile of
the other birds. The advantage of 0.54 percentage points missed
the two-point target and gave one-sided p = .161 across ten
listeners. Choosing the faster response gives 57.30%.

[Plan](PLAN.md) · [Results](results.json) · [Repeated control](coin.json)
· [Between listeners](../0418-shared-grid/)

## Two starts in the same half hour

Take two matched settings within one recording. A bird called
100–800 ms after a predicted playback and after a predicted
empty slot. Both settings require two seconds of preceding quiet
and no other predicted playback during the response window.
Give the two delays to a classifier. It chooses whichever delay
falls in the more probable bin in the earlier live conversations.
The reference profiles, smoothing, bins and presentation schedules
come from 0415–0418. There is no information from the number of
times the bird called, or from the sound of a reply.

The 5,632 starts following sounds and 12,855 at empty slots
enter 254,714 possible matched comparisons in 301 blocks. These
overlap substantially. Average all comparisons within each block,
giving half credit to ties, then weight blocks by the harmonic
mean of eligible sound and silence counts. Average sessions per
bird, then birds equally.

| Anonymous bird | Own profile | Other 20 | Shorter delay |
|---|---:|---:|---:|
| 0 | 62.7% | 61.4% | 55.4% |
| 3 | 53.1% | 50.3% | 52.2% |
| 5 | 61.1% | 60.1% | 55.5% |
| 6 | 48.5% | 49.4% | 53.2% |
| 7 | 62.8% | 63.8% | 59.5% |
| 9 | 66.7% | 65.5% | 59.0% |
| 10 | 70.8% | 70.5% | 63.8% |
| 11 | 75.2% | 74.8% | 70.9% |
| 15 | 59.9% | 57.3% | 52.7% |
| 17 | 53.1% | 55.5% | 50.7% |

The individual profile beats the general profile in seven of
ten birds, and the shorter-delay rule in nine. A different
question is whether each individual profile helps more than a
random other profile. Jointly shuffling the ten names with their
corresponding leave-one-out means gives +0.54 points against
−0.73 on average (p = .038). This does not rescue the planned
comparison. Without the listener's silence requirement, the
gain falls to +0.13 points. On 90 s blocks it is −0.05.

## Earlier times and false labels

* Move the listener's entire test region three seconds earlier,
  retaining sound and empty labels. Own, general and shorter give
  50.6%, 51.1% and 51.4%. Restrict the original test to local
  detector agreement and the scores are 61.5%, 61.0% and 57.3%.
* At 200–800 ms even the simple shorter rule gives 61.9%, versus
  61.6% for the individual. The shape advantage is sensitive to
  short elapsed times where overlap or masking may affect
  detection. Starting at 250 ms gives 61.4% and 61.3%.
* The first fair coin split of empty slots happened to give an
  advantage of 0.65 points with sign-flip p = .022. Repeating
  that control 4,096 times gave average accuracies of 49.99% and
  49.99%. A gain that large occurred 58 times, that small a
  sign-flip p occurred 97 times, and 210 draws had p ≤ .05.
  This further argues against reading a small favorable result
  in isolation.

Even if timing can distinguish listeners, different timing
profiles may order the two delays the same way. Detected starts
are classified by association with an estimated sound slot.
No observation labels the intention behind the call.

Run `run.py` then `empty_slots.py` in the 0418 environment. Tests
compare both the histogram algorithm and coin calculation with
literal pair comparisons.

**What changed.** Use a general timing profile as the default
for this within-bird task. Keep separate scores for identifying
the listener and for recognizing a start associated with sound.
