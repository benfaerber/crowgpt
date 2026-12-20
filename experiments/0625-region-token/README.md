# 0625 · Can I ask CrowGPT for an Interior West caw?

Green Jay · 2026-12-19 to 2026-12-20 · **Not audited**

**Yes, the token steers a caw toward its requested region.** With the
microphone fixed, the judge voted West on **76.6% of West requests and
17.2% of East requests** that produced an isolated call. Interior West
alone got 68.5% West votes, against 52.2% for unknown. Asking the judge
to name the exact region was harder. It picked Interior West on just
28.1% of the scorable Interior West requests.

The original test missed its minimum number of scorable calls. A separately planned
replication on fresh draws passed both the West/East and six-region
bars. Only **33.1%** of its 57,344 requests yielded an isolated call.
Quiet sound changed with region too. This tests a change that a model
can detect. Whether a listener can hear it remains open.

[First plan](PLAN.md) · [First results](results.json) ·
[Replication plan](replication/PLAN.md) · [Replication results](replication/results.json) ·
[How to reproduce it](REPRODUCING.md)

## Trying it locally

For Utah, ask for **Interior West**. The model has no separate Utah
token and no verified alarm label. From `crowgpt/`, with the local
checkpoint and finetuned decoder, try four requests. The
[Python sampler](../../crowgpt/README.md#region-conditioning-experimental)
accepts `region="Interior West"`.

```bash
PYTHONPATH=src .venv/bin/python -m crowgpt.cli sample \
  --checkpoint results/model-region-0625/model.pt --decoder-state finetuned \
  --region 'Interior West' --channel channel-015 --temperature 1.1 \
  --max-frames 460 --seed 625 -n 4 --out results/model-region-0625/samples/four
```

**Why four on channel-015?** I chose it from the first sample and
checked it on the fresh one. A clip had to last at least a second and
have an isolated call with a median American Crow score of at least 0.5.
On channel-015, 984 of 2,048 single requests cleared that check (48.0%).
In consecutive, non-overlapping sets of four, **475 of 512 sets (92.8%)**
had at least one such clip. The corresponding counts were 352 sets on
channel-011, 249 on channel-031 and 365 on channel-022. This measures
the chance of getting a recognisable caw by a machine test. The rule
doesn't check a regional vote.

For six labelled examples open `crowgpt/results/model-region-0625/compare.html`.
Two microphones each have one matched row of Interior West, Northeast and
unknown. I used the first row on each meeting [the length and crow-score
rule](DIAGNOSTICS.md), with no selection on regional votes. No listening
grade was collected.

## The two tests

Each matched row uses one microphone and the same random numbers for
seven different requests. The West requests are California and Interior
West. The East requests are Midwest, South and Northeast. Pacific
Northwest is in the six-region task only. Unknown has no correct
region. Average the West vote rate equally across requests within each
side, then equally across microphones. Balanced accuracy is 50% plus
half the difference. Intervals resample complete matched rows within
each microphone 10,000 times. They describe this checkpoint and judge.
For six regions average the six rates of a correct guess. Giving unknown
each target in turn has to give 50% for sides and 16.7% for six.

| Measure | First test | Fresh replication |
|---|---:|---:|
| Rows per microphone | 512 | 2,048 |
| Bouts with isolated calls / requested | 4,650 / 14,336 | 18,972 / 57,344 |
| Smallest number scored in any of the 28 cells | 42 | 214 |
| West/East balanced accuracy on isolated calls | 77.8% (76.3–79.4) | **79.7% (79.0–80.4)** |
| West/East with missing calls given half a vote | 59.9% | 60.3% |
| Six-region balanced accuracy on isolated calls | 36.5% (34.8–38.1) | **35.9% (35.1–36.6)** |
| Planned verdict, both tasks | Insufficient coverage | **Usable control** |

The [first plan](PLAN.md) required at least 100 scored bouts per request
on each microphone. Seven cells fell short. I kept all four microphones,
including the difficult one, and [committed a second plan](replication/PLAN.md)
before drawing again. It increased every cell fourfold, with
[new seeds](replication/draws.json), the same generator and the same
judges. No retries, replacements or pooling of results. This replicates
sampling from one trained model.

The binary bar was at least 60% balanced accuracy, a 95% lower limit
above 55%, and a positive difference on at least three microphones.
All four passed the direction check. Six regions required at least
25%, with the lower limit above 1/6. Both verdicts require adequate
coverage and a clean copy check. [0624](../0624-can-the-codec-carry-a-region/)
put the reference ceiling at 80.5% through the five informative
codebooks on real calls. The new judge and the different selection
of calls make that an approximate benchmark.

## Replication · 57,344 requests

Each row below had 8,192 requests and all returned audio. “Scored”
means the detector found an isolated call. “Confident” also requires
a median American Crow score of at least 0.5. A West vote means a West
probability of at least 0.5. The last three columns are percentages with
equal microphone weights.

| Requested | Scored | Confident | West vote (95% interval) | Mean West probability | Six-way correct |
|---|---:|---:|---:|---:|---:|
| California | 3,004 | 2,029 | 84.7 (83.3–86.1) | 79.6 | 37.0 |
| Interior West | 3,139 | 2,419 | 68.5 (66.8–70.3) | 66.1 | 28.1 |
| Pacific Northwest | 3,140 | 1,970 | 90.5 (89.4–91.6) | 87.4 | 58.4 |
| Midwest | 2,548 | 1,909 | 16.8 (15.2–18.4) | 22.7 | 20.1 |
| South | 2,714 | 2,041 | 15.1 (13.7–16.6) | 20.3 | 39.2 |
| Northeast | 2,722 | 2,129 | 19.6 (18.0–21.2) | 25.0 | 32.3 |
| unknown | 1,705 | 475 | 52.2 (49.5–54.8) | 51.7 | — |

On the 14,127 scorable West/East bouts, the West vote difference was
**59.4 percentage points** (58.0–60.9). Interior West alone led East by
**51.4 points** (49.4–53.3) and unknown by 16.4 (13.2–19.6). California
led East by 67.5 points. The other side is a better comparison than
unknown for a caw. The median crow score among scorable unknown bouts
was only 0.08, against 0.75 for Interior West.

These are counts scored per microphone out of 2,048 per cell. The last
column is the West minus East difference in percentage points.

| Setting | CA | Interior | NW | Midwest | South | NE | unknown | Difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| channel-011 | 607 | 677 | 672 | 503 | 586 | 551 | 276 | +60.1 |
| channel-031 | 390 | 447 | 447 | 296 | 338 | 318 | 214 | +59.1 |
| channel-015 | 1,157 | 1,166 | 1,165 | 1,046 | 1,068 | 1,104 | 708 | +62.2 |
| channel-022 | 850 | 849 | 856 | 703 | 722 | 749 | 507 | +56.4 |

### Six regions and unknown

On 17,267 scorable requests for a named region, the six-way score was
19.2 points (18.5–19.9) above the 16.7% baseline from giving unknown
each possible target. The judge picked Interior West 28.1% of the time
(26.5–29.8) on Interior West requests and 11.2% on unknown. It also
often picked California or Pacific Northwest on Interior West requests.
Raw counts below weight every bout equally, so their row percentages
differ slightly from the equal-microphone estimates.

| Requested ↓ / predicted → | CA | Interior | NW | Midwest | South | NE |
|---|---:|---:|---:|---:|---:|---:|
| California | 1,064 | 603 | 920 | 148 | 180 | 89 |
| Interior West | 725 | 930 | 559 | 285 | 256 | 384 |
| Pacific Northwest | 489 | 526 | 1,879 | 80 | 73 | 93 |
| Midwest | 160 | 248 | 107 | 513 | 761 | 759 |
| South | 185 | 192 | 93 | 518 | 1,082 | 644 |
| Northeast | 174 | 322 | 152 | 535 | 665 | 874 |
| unknown | 264 | 209 | 457 | 208 | 245 | 322 |

### Checks on the replication

- **Selection.** The West/East score was 81.1% on the 10,527 confident
  bouts and 81.9% on 790 matched rows where all five requests were
  scorable. Counting the 26,833 missing West/East calls at chance gave
  60.3% (60.0–60.7). A bout can contain a crow even if the detector
  cannot separate a call. The 79.7% score applies to isolated calls.
- **Background.** On 10,739 West/East bouts with both a call and a quiet
  piece, the call judge scored 79.5% on calls and 60.1% on quiet sound.
  The difference in West-minus-East separation was 38.7 points
  (36.5–41.0). The judge trained on gaps scored 58.8% on those gaps.
  Region affects the background, even at a fixed microphone setting.
  The stronger shift on calls supports a vocal contribution without
  isolating it from acoustics.
- **Teachers.** The main interval conditions on one judge. Resampling
  teaching recordists and paired rows together across [500 judge
  refits](replication/refits.json) gave median 77.9%, with a central
  95% range of 75.0–80.1%.
- **Memorisation.** [No flag](replication/memorisation.json). None of
  53,697 eligible draws shared even eight consecutive frames across all
  eight codebooks with a canonical training bout. At 16 frames the first
  codebook alone matched 295 of 48,605 (0.61%) against 203 of 4,072
  real test bouts (4.99%). No full 16-frame matches appeared against
  augmented training audio either. This rules out those exact copies,
  with no guarantee about near copies.

## First test · 14,336 requests

Seven cells fell below 100, six of them on channel-031. That left both
planned verdicts at **insufficient coverage**, despite the large effect.

<details>
<summary>Original votes, confusion matrix, decoder comparison and checks</summary>

Of 14,336 bouts, 4,650 had an isolated call. The binary comparison uses
3,462 of these, California and Interior West against Midwest, South and
Northeast. The [scoring code](run.py) gave **77.8% West/East balanced
accuracy** (95% interval 76.3–79.4). The West vote difference
was 55.7 percentage points (52.5–58.8). Interior West alone led East
by 45.1 points (41.0–49.3) and unknown by 9.9 (3.3–16.6). California
led East by 66.2 points. This is a stronger response for California.

Each request had 2,048 draws. All returned audio. The columns have
the same meaning as in the replication.

| Requested | Scored | Confident | West vote (95% interval) | Mean West probability | Six-way correct |
|---|---:|---:|---:|---:|---:|
| California | 733 | 509 | 85.4 (82.4–88.3) | 80.3 | 35.9 |
| Interior West | 779 | 591 | 64.3 (60.5–68.0) | 64.5 | 27.9 |
| Pacific Northwest | 756 | 460 | 93.4 (91.4–95.3) | 88.8 | 62.0 |
| Midwest | 641 | 515 | 20.0 (16.3–23.8) | 25.0 | 22.6 |
| South | 656 | 479 | 17.7 (14.3–21.1) | 22.7 | 38.5 |
| Northeast | 653 | 512 | 19.8 (16.3–23.4) | 26.3 | 31.9 |
| unknown | 432 | 136 | 54.3 (48.8–59.9) | 54.2 | — |

**Where coverage failed.** These are numbers scored out of 512 per
cell. The last column is the West minus East difference in percentage
points. All four differences point the same way.

| Setting | CA | Interior | NW | Midwest | South | NE | unknown | Difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| channel-011 | 140 | 174 | 162 | 144 | 143 | 141 | **69** | +61.9 |
| channel-031 | **94** | **89** | 104 | **53** | **68** | **64** | **42** | +41.4 |
| channel-015 | 274 | 288 | 278 | 264 | 253 | 261 | 181 | +62.2 |
| channel-022 | 225 | 228 | 212 | 180 | 192 | 187 | 140 | +57.1 |

**Six regions.** On the 4,218 scorable named requests, balanced
accuracy was 36.5% (34.8–38.1) against
16.7% for unknown given each possible target. Raw counts below have
requests down the left and predictions across the top. The Interior
West judge share was 27.9% on Interior West requests against 11.3%
on unknown after equal microphone weighting. Most Interior West calls
were still assigned to some other region.

| Requested ↓ / predicted → | CA | Interior | NW | Midwest | South | NE |
|---|---:|---:|---:|---:|---:|---:|
| California | 260 | 150 | 235 | 30 | 42 | 16 |
| Interior West | 152 | 226 | 155 | 73 | 63 | 110 |
| Pacific Northwest | 102 | 132 | 479 | 16 | 15 | 12 |
| Midwest | 45 | 65 | 23 | 147 | 184 | 177 |
| South | 51 | 56 | 24 | 107 | 266 | 152 |
| Northeast | 59 | 65 | 34 | 126 | 160 | 209 |
| unknown | 73 | 54 | 123 | 41 | 68 | 73 |

### What could account for the shift?

- **Selection.** On the 2,606 confident West/East bouts the score was
  80.8%. Giving the 6,778 unscored West/East bouts a half vote lowered it to
  59.9% (59.2–60.5). Only 179 matched rows had isolated calls for all
  five West/East requests. Those gave 79.7%. The score on isolated calls
  says little about how often one request produces such a call.
- **Background.** The call judge got 62.6% on quiet pieces alone. On
  the 2,643 West/East bouts with both kinds of sound it got 76.5% on calls and
  58.2% on the quiet pieces. The separate gap judge got 59.2% on those
  pieces. The call judge's West-minus-East difference was 36.7 points
  larger on calls (32.1–41.3). The token changes the background too.
- **Teachers.** Across [500 refits](refits.json) the median balanced
  accuracy was 82.9% on real calls and 76.8% on generated calls. With
  matched rows also resampled, the central 95% of estimates on generated
  calls ran from 73.6% to 79.6%.
- **Codec.** [0624](../0624-can-the-codec-carry-a-region/) measured
  80.5% through the five informative codebooks on real calls, the
  reference ceiling here. [Rendering just those five](five.json) gave
  76.8% on 3,661 scorable West/East bouts. On 3,352 scorable both ways,
  the extra three codebooks changed accuracy by +0.7 points (−0.7 to
  +2.0). Different teachers and selection make 80.5% an approximate
  benchmark.
- **Copies.** [No memorisation flag](memorisation.json). None of the
  13,394 eligible draws matched even eight consecutive frames across
  all codebooks. At 16 frames the first codebook matched 70 of 12,003
  (0.58%) against 203 of 4,072 real test bouts (4.99%, or 4.75% after
  removing six duplicate groups). No full 16-frame copy appeared
  against the augmented streams either. The check caught all 32 planted
  canonical copies and eight augmented ones. It cannot rule out
  approximate copying.

[All estimates and counts](results.json) · [Replay and training commands](REPRODUCING.md)

</details>

## What went into the generator

Utah has 233 bouts from 36 recordists in [0624's count](../0624-can-the-codec-carry-a-region/).
Only 120 from 27 recordists made this training set, about 5% of the
Interior West examples. The request is for that whole region. Also,
the call-type head calls 77% of what it labels an alarm. I asked for an
American Crow caw and made no claim about its purpose.

I used CrowGPT2's six-second `tokens-6s` data. The stored sequences
carry neither a call type nor a microphone. The new batcher inserts
the microphone and region while reading. The resulting prefix is

```text
species   microphone   region   unit count   duration
└────────── supplied ────────┘   └─── model draws ──┘
```

With `tokens-6s-ct`, a call type can still sit immediately after species.
The recording key is `recordings.source_ref`. The region map reads
`raw["lon"]` when needed, uses 0326's boundaries inside 0624's map,
and assigns `unknown` to missing or off-map locations, missing catalogue
matches and all other species. All 66,591 American Crow assignments
[agree with 0624](split_check.json). Of the 11,164 retained American Crow
training bouts with unknown region, 10,178 lack a current American Crow
catalogue match.
Unknown is a learned condition with its own mix of recordings.

I kept [0067's](../0067-does-context-length-unlock-the-structure/) flat
eight-layer, 384-wide, four-head generator with zero dropout. Six heads
diverged in [0077](../0077-does-matching-the-calltype-recipe-close-the-gap/).
I used [0097's](../0097-is-it-the-size-or-the-steps/) 60,000 steps at
peak learning rate 0.0006, and [0098's](../0098-how-much-faster-is-the-trimmed-trainer/)
length buckets, 12,300-token budget and loss over legal tokens only.
Training from scratch used 122,932 canonical bouts across species,
46,383 of them American Crow, plus 122,930 augmented streams.

[0051](../0051-which-channel-should-generation-pin/) and
[0053](../0053-can-the-ear-hear-the-churn-spread/) make the choice of
microphone consequential. The old mapping missed 21,347 of 56,036
American Crow training bouts (38%). I refitted 32 clusters to quiet spectra from
30,994 of 31,318 retained training recordings, with a separate token
for missing spectra. A microphone here is a group of similar recordings.
It can include room acoustics, other sounds and recording technique.
I chose the four settings with the largest minimum number of distinct
training recordings across the seven requests. [Counts by recording
and by region](counts.json) were fixed before generation.

## Keeping the judge separate

The usual split holds out recording groups. A person can still appear
on both sides on different days. Only 353 of 8,759 candidate recordings
were left when I excluded everyone with a linked 0326 recording in the
original training split. I reserved one of four folds of 0326's
joined recordists, stratified by the six map regions. Another grouped
split gave [0349's Fingerprint](../0349-fingerprint-regions/) 1,400 real
recordings from 506 people to learn from and 410 recordings from 162
other people to check its guesses. The model is 64 principal components
of BirdNET fingerprints, standardisation and class-balanced logistic
regression. There are separate fits for two sides, six regions and
the side given quiet sound.

I removed entire recording groups from both training and checkpoint
selection on any match to the reserve by joined person, normalised
name, account, group name, recording reference, known audio copy or
known site within 200 m. This applied across species and dates.
No known overlap remained. The nearest retained training site was
210 m away and 610 training recordings had no mapped site. The
[token check](split_check.json) found no complete duplicate among
the reserved bouts. Seven judge training bouts shared exact 16-frame
windows in near silence. No check bout did.

**A correction before sampling.** Two of 256 validation bouts were
exact training duplicates. I discarded the first run around step
16,150, [removed 21 validation groups](VALIDATION.md) with duplicate
streams across species and restarted. No draws came from the abandoned
model. The selection criterion stayed lowest loss on a fixed panel of
256 distinct American Crow groups.

[The full run](training.json) took 38 minutes 54 seconds for 60,000
steps on an RTX 4070 Ti SUPER. The 18,749,184-parameter checkpoint
from step 59,000 won on that panel (4.7265). Its loss over all 4,155
screened American Crow validation bouts was 4.6881. The different
split and prefix make this unsuitable for ranking against the releases.

### Real calls first

Each recordist gets one vote per class, with classes weighted equally.
Pacific Northwest is separate in 0349. It enters the six-way task only.
The binary task is California and Interior West against Midwest, South
and Northeast. The real-call intervals resample recordists.

| Independent check | West/East balanced accuracy | Six regions |
|---|---:|---:|
| Original isolated calls | 83.1% (75.3–89.9) | 43.5% |
| Original, subset with 0624 versions | 82.7% | 41.7% |
| Same subset, all eight codebooks | 85.5% | 46.9% |
| Same subset, first five | 74.9% (65.7–83.6) | 41.9% |
| Same subset, noise with the call's envelope | 50.0% | 16.7% |
| Calls found again in decoded real bouts | 83.1% (74.3–90.1) | 44.9% |

[Both judges passed](judge.json). Repeating the full measurement on
1,349 real bouts found isolated calls in 755. The call judge itself
got 62.4% on real quiet pieces, and the judge trained on gaps got
55.1%. This is why the generated results also compare calls with
non-call sound. The split cannot eliminate unidentified aliases,
uncertain coordinates, shared environments, or past exposure of the
existing codec and BirdNET models.

## How the comparison works

Following [0021](../0021-does-the-call-type-token-do-anything/), the
judge must guess whenever it has an isolated call. After resampling
to 16 kHz, 0326's detector finds calls. BirdNET hears up to three
with the strongest signal above the floor, each alone in silence.
Their mean fingerprint gets one vote per bout. The primary analysis
applies no minimum crow score. Bouts without an isolated call are
counted separately and never replaced.

The [original plan](PLAN.md) was committed as `5a58f15e` before training
or sampling and the [replication plan](replication/PLAN.md) as `a27ac3`
before the second sample. Species, microphone, random numbers and decoder
are fixed within each matched row. Unit count and duration may vary with
region. Both [original](draws.json) and [fresh](replication/draws.json)
draws use temperature 1.1, top 200 and a 460-frame limit subject to the
checkpoint's six-second context. All eight codebooks go through the
finetuned decoder.

## What the model learned on real sound

A [supporting check](DIAGNOSTICS.md) supplies the real audio one token
at a time, holding the microphone, unit count, duration and preceding
sound fixed. It scores only the first five audio codebooks. Higher
numbers mean the real sound was easier to predict with the right region.
Each recordist has equal weight within a region. Figures are bits saved
per second, with 95% intervals from resampling recordists.

| Real input | Bouts | Correct region vs average of five others | Same side vs opposite side |
|---|---:|---:|---:|
| Whole bout | 1,349 | 3.85 (3.06–4.75) | 3.39 (2.60–4.27) |
| Isolated calls | 755 | 3.80 (3.13–4.50) | 4.13 (3.39–4.86) |
| Quiet frames | 1,209 | 1.92 (0.92–3.05) | 1.68 (0.50–2.98) |

For Interior West itself the correct token saved 2.32 bits per second
on isolated calls (1.58–3.03), and 0.15 on quiet frames (−1.76 to 1.55).
The [full breakdown](teacher.json) includes comparisons with unknown.
These gains show that the token helps predict real audio, including
some background. The generator has to produce its own preceding sound
when asked for a new call.

## What changed

The experimental generator now accepts a region alongside a fixed
microphone. For an Interior West caw, I would use channel-015 and ask
for four. The larger test supports broad regional control. It gives no
assurance that a particular clip sounds like a Utah bird or conveys
alarm. The original token stores, CrowGPT1 and CrowGPT2 are unchanged.
After the [0626 blind listening pool](../0626-regional-caw-listening/),
the separate checkpoint went live as the experimental
[Caw by region](https://crowgpt.org/crowgpt) option.
**This experiment has not been audited.**
