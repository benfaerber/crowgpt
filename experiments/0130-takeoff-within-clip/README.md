# 0130 — Does a crow's caw change when it takes off, inside one clip?

> **Pre-registration, written 2026-12-11 before any caw in the video corpus
> was segmented for this experiment, before any contact sheet was rendered
> and before any frame was looked at.** Everything under **Protocol** is
> fixed by the commit that adds this file. Anything reported outside it is
> labelled exploratory.

## Question

0128 compared flying crows with perched ones across recordings and found the
caw no shorter once loudness was controlled: a flying crow is usually far
from the microphone, and a quiet caw measures short. It also had three clips
in which a crow took off mid-shot with caws on both sides, and in all three
the caw got narrower. Three clips mean nothing, but the design is the right
one: the same bird, the same microphone, the same background, seconds apart.

0129's video index lists 479 steady-camera clips in which a tracked bird
appears to take off. This experiment checks those candidates by eye, blind,
and asks whether caws after a take-off are narrower than caws before it in
the same clip.

## Protocol

### Clips

From 0129's survey of the local video corpus, only clips on a steady camera
with no cut:

- **event clips**: at least one take-off or landing candidate (a tracked
  bird whose crops switch between reading as perched and reading as flying,
  two looks a second apart on each side);
- **control clips**: a bird tracked, and no take-off or landing candidate.

### Caws (`caws.py`)

One audio pass over every event and control clip, the first 300 s of each.
BirdNET windows with a *Corvus* species at confidence 0.25 or more are the
only place caws are looked for. Inside them 0103's segmenter finds caws
(80–700 ms, 700–4500 Hz), with no cap on how many. For each caw:

- `fwhm_s`: 0128's full width at half maximum of the caw's own peak. This is
  the **primary measure**, chosen because it is the one that moved in 0128's
  three clips and the one least bent by loudness.
- `dur_s` (0103's envelope duration), `f0_med_hz` and `harmonic_ratio` (from
  0103's 44 features): secondary measures.
- `snr_db`: the caw's peak against the 10th percentile of the 10 ms
  crow-band envelope in its BirdNET window, in dB.
- `p_several`: 0109's crowd score for its window.

A caw that touches the edge of its three-second window is dropped: its
width there is set by the window, not the bird. This pass sees no video and
knows no event times.

### Sheets (`sheets.py`) and blind coding

A candidate event gets a contact sheet when the clip has at least one caw in
`[t − 10, t − 0.5]` and one in `[t + 0.5, t + 10]`, `t` being the index's
time for it. At most two events of a kind per clip and three per uploader
(earliest first, clips in key order). All such take-offs are rendered;
landings are capped at 150 and decoys at 60, both by a seeded shuffle.

A **decoy** is a moment in a control clip, on its longest track, where the
index reads no event. Decoys measure how often a coder sees an event that is
not there.

Each sheet is 16 frames 0.4 s apart, from 3.2 s before `t` to 2.8 s after,
each stamped with its time in the clip, with a thin box on the bird the index
was following. Sheets carry a shuffled opaque number and nothing else: not
the kind of candidate, not the audio, not the clip.

Every sheet is coded twice, by two coders who do not see each other's
answers and are not told the hypothesis:

- `event`: `takeoff` | `landing` | `both` | `neither` | `unclear` — what the
  boxed bird does;
- `event_t_s`: the time stamped on the first frame in which it is clearly in
  the air (take-off) or clearly down (landing);
- `sustained`: whether the new state lasts to the last frame the bird is
  seen in (a bird that flies out of shot counts as sustained);
- `corvid`: `yes` | `no` | `unclear`;
- `birds_in_view`: `1` | `2+`;
- `notes`.

An event is **verified** when both coders give the same `event` (`takeoff`
or `landing`), both say `sustained`, neither says the bird is not a corvid,
and their times are within 1.0 s. Its time is the mean of the two, less
0.2 s (half a frame gap). `labels.json` is frozen and committed before
`paired.py` is first run.

### The comparison (`paired.py`)

For a verified event at time `t`, the **before** caws lie wholly in
`[t − 6, t − 0.5]` and the **after** caws wholly in `[t + 0.5, t + 6]`, each
window cut short at any other event the index lists in the clip. An event
needs one caw on each side. Its `Δ` is the median after less the median
before. An uploader's `Δ` is the mean over their events, and the uploader is
the unit everywhere.

**Primary: verified take-offs, `fwhm_s`.** Three tests, all one-sided for a
narrower caw after take-off:

1. **Paired.** Wilcoxon signed-rank on the uploaders' `Δ` against zero.
2. **Against ordinary drift within a clip.** Caws may change over a clip
   for reasons that have nothing to do with flight (0126 found exactly such
   a drift in bird counts). Control clips get pretend events: 1,000 times,
   each control clip is given a moment at the same relative position in the
   clip as a randomly drawn verified take-off, and the same `Δ` is computed
   under the same rules. The p-value is the share of those 1,000 medians at
   or below the observed median.
3. **With loudness taken out.** A bird that flies away gets quieter, and a
   quieter caw measures narrower. The slope of `fwhm_s` on `snr_db` is
   fitted inside control clips (both demeaned by clip, clips with four or
   more caws), and each event's `Δ` has that slope times its change in
   `snr_db` subtracted. Wilcoxon again.

Verdicts, fixed now:

- **Take-off narrows the caw**: all three at p < 0.05.
- **Explained by distance**: tests 1 and 2 at p < 0.05, test 3 not.
- **Null**: anything else.
- **Underpowered**, whatever the p-values: fewer than 20 uploaders.

**Secondary**, reported whatever the primary says:

- S1 **Landings as the mirror.** The same three tests on verified landings,
  one-sided for a *wider* caw after landing.
- S2 **Other measures.** `dur_s`, `f0_med_hz` and `harmonic_ratio` on the
  take-offs, paired test two-sided, Holm-corrected across the three, each
  with its loudness-adjusted version.
- S3 **One bird only.** Take-offs where both coders saw one bird, the index
  never has more than one in shot, and every caw used has `p_several` below
  0.583 (0128's cut). This is where the caller is least in doubt.
- S4 **How good the index's candidates are.** The share of take-off and of
  landing candidates the coders verified, the share of decoys either coder
  called an event, and how often the two coders agreed.
- S5 **Other windows.** 3 s and 10 s either side instead of 6; and two caws
  required on each side instead of one.
- S6 **Calling rate.** Caws per second before and after, descriptive.

### What this design cannot do

It cannot say the bird that took off is the bird that called. With several
crows about, the caws may come from the ones that stayed; that pushes the
result toward nothing, and S3 is the check. And a take-off is not only
flight: something made the bird leave, and the caw may answer that instead.
