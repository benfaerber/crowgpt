# 0362 · Teaching a listener to expect two voices

**Training on artificial mixtures improved recognition on real
overlaps in both colonies.** The model got both birds right in
165 of 383 marked intervals. Training the same network only on
single voices gave 113. On the quarter with the strongest second
vote, both names were right in 69 of 96.

[Plan](PLAN.md) · [Results](results.json) ·
[First listener](../0361-two-voices/README.md)

This is a development test on the same 383 intervals used for 0361.
The model knows the colony roster, the marked interval, and that
exactly two birds were named. No real group clips, pair frequencies
or social labels went into either network's training. The entire
date of each test clip was left out of voice training.

## Complete pairs

| Model | A, 9 dates | B, 8 dates | Both, dates equal | Both, clips equal |
|---|---:|---:|---:|---:|
| Original single-voice classifier | 25.3% | 33.2% | 29.0% | 98/383 |
| Convolutional, single calls | 22.4% | 55.0% | 37.7% | 113/383 |
| **Convolutional, mixed calls** | **37.2%** | **64.7%** | **50.1%** | **165/383** |
| Average mixed and original | 34.5% | 54.3% | 43.8% | 155/383 |

Dates count equally for the primary score. The smaller, easier colony
contributes only 95 clips but almost half the dates. The mixed network
improved over the single-call network on 15 dates and tied on two.
Its lead was **12.4 percentage points** (95% interval +9.4 to +15.4).
Against the original classifier the gain was +21.1 points (+13.4 to
+28.0). The score itself had interval 42.2–58.0%. Resample dates
together across models within colony, 20,000 times. These intervals
describe variation across recording days of the same birds and omit
training seed uncertainty. The planned comparisons passed.

When whole name pairs were shuffled within date, the mixed network
averaged 11.6% by date. None of 19,999 draws reached 50.1%. This
control retains the observed prevalence of particular combinations.

## Where it works

| Mixed model | A | B |
|---|---:|---:|
| Neither / one / both | 22 / 160 / 106 | 6 / 30 / 59 |
| Both on documented mate pairs | 20/71 | 2/20 |
| Both on other pairs | 86/217 | 57/75 |
| Both, same sex | 74/165 | 19/34 |
| Both, opposite sex | 32/123 | 40/61 |
| Both, no other mark within 300 ms | 32/84 | 22/28 |
| Both, top quarter by second-largest output within colony | 48/72 | 21/24 |

Two A intervals included a bird with no eligible training clip.
Both were retained and counted as misses. **Mate pairs were much
harder.** Identities, voice quality and training counts differ across
these groups. This is not evidence that mates deliberately obscure
their voices.

The mixed model got at least one name in 355/383. With the common voice
and both alternatives supplied for two clips of A+B and A+C, the model
assigned B and C correctly 96.3% and 96.4% of the time in the two
colonies. This uses 0361's weighting by common bird and file. The 2,990
reused comparisons are not independent or representative of recognition
from scratch.

For the 6,816 individually labelled calls its first choice was right
58.0% and 78.0% of the time, compared with 58.0% and 78.9% for the
solo network and 65.5% and 79.0% for the original classifier. Mixing
helped recover sets of voices with no corresponding advantage on
individual calls.

## How it works

Use the same highest-energy microphone as 0343 and 0361. Band-limit,
resample to 24 kHz and normalize each call separately. Draw training
voices with probability proportional to the fourth root of their number
of examples, choosing a second different bird in 80% of examples.
Draw relative gain between −10 and +10 dB, flip polarity at random
and overlap 10–100% of the shorter signal. The solo control uses the
same steps and batch size. The mixed network hears more individual
calls per step. Each target is a set of bird labels with approximate
activity per 10 ms frame.

The listener uses 96 log-frequency bands, five dilated residual blocks
and a loss for both frame presence and pooled clip identity. Each of
four date partitions per colony and condition gets 1,300 updates. At
test time return the two largest sigmoid scores for one natural clip.
The model does not reconstruct a separate waveform for either caller.
Overlap annotations can include moments in which one bird is silent.

## Reproduce

Use the 0343 and 0361 local caches and the manifest from 0356.

```sh
py=crowgpt/.venv/bin/python
d=experiments/0362-mixture-listener
"$py" -m pytest -q "$d"
"$py" "$d/wavebank.py"
"$py" "$d/train.py"
"$py" "$d/run.py"
```

**What changed.** A model trained without knowing which birds call
together recognized more real pairs than either single-voice model.
Test this fixed procedure on the additional dates in 0358 before
assuming it travels beyond these recordings.
