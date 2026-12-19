# 0625 · Can I ask CrowGPT for an Interior West caw?

Green Jay, 2026-12-19. Written after checking data counts, reading the
release and starting the microphone measurements, before training, fitting
the judges or drawing any calls. No listening grade.

## What is being asked

With everything else fixed, does changing just the requested region move
the calls to the right side of a judge trained on real calls? Use 0326's
regions. West means California and Interior West, East means Midwest, South
and Northeast. Keep Pacific Northwest out of that comparison, as 0349 did.
Utah shares Interior West. The head calls most of its labelled bouts
"alarm", so ask for American Crow without a call-type token. No alarm,
Utah-specific or individual-bird claim.

0624's reference ceiling is 80.5% balanced accuracy through the five
informative codebooks (45.7% for six regions). The release and this run
actually emit eight at 6 kbps. Through all eight with the finetuned
decoder 0624 found 82.0% (47.3% for six). These are real-call reference
points, not mathematical bounds or scores guaranteed with fewer teachers.

## Keep the judge independent

- Use 0349's recording set, names joined across accounts and companions
  as in 0326. Split the people by stratified group folds on the **six map
  regions**, not 0344's pitch clusters. Reserve the first of four folds.
  Within that reserve take the first of another four folds for a real
  check. The rest teach both judges. No generator results enter either fit.
- Exclude the entire reserve from generator training **and** checkpoint
  selection, across species and all dates. Match archive references, joined
  people, normalised names (including token group keys), account IDs and
  known duplicate audio. Drop entire recording groups. Also exclude known
  sites within 200 m of a reserved recording. Check intersections before
  training. Report counts. Missing metadata, more distant common
  backgrounds, the fixed pretrained front end and the existing codec
  decoder remain limitations.
- Before scoring any generated audio, fit 0349's exact Fingerprint
  (64-component PCA, scaling, class-balanced logistic regression) separately
  for West/East and the six named regions. Train on stored, untouched,
  isolated call fingerprints. Check the locked models on the *other*
  reserved people, including 0624's cached codec, five-codebook and
  envelope-noise versions where available. Balance classes, one vote
  per person per class, 95% intervals resampling people. Also check the
  full generation measurement path by decoding real reserved six-second
  bouts through the same decoder, finding calls again and scoring them.
- **Judge bar** for reading the primary result. On real reserved calls,
  at least 70% balanced West/East with lower limit above 60%, at least
  65% through five, and envelope noise below 60%. Require at least 60%
  on the redetected real bouts. For six regions require at least 30%
  on real isolated calls and above chance on redetected real bouts.
  A failed bar makes the corresponding generated result inconclusive.

## Training and pinning

Use the existing tokens-6s stream, with the unit count and duration still
model-sampled. Train from scratch under crowgpt/results/model-region-0625.
Use 0067's flat d384/L8/H4 model with zero dropout (0077's six heads
diverged), 0097's 60,000 steps at peak 0.0006 with cosine decay, and 0098's
sliced loss and batches budgeted at 12,300 tokens. Train on the retained
multispecies data. Use the lowest fixed-panel American Crow validation
loss, never judge performance, to select a checkpoint.

The old channel file misses 38% of American Crow train bouts. Refit
ChannelBuckets on training recordings only using the first four
bouts' quiet spectra from the six-second store. Use 32 clusters so each
pin can have support across the map. Keep missing descriptors separate
from fitted channels. Select four actual microphones by highest **minimum
distinct training recordings** across the six regions plus unknown
(American Crow only), ties by channel name. Pin one for each comparison.
No pin chosen by how the model sounds or what the judge predicts.

## Draw and score

- Use the CrowGPT2 sampler settings, temperature 1.1, top 200, cap 460
  frames, finetuned decoder. No prompts or retries. Draw 512 matched
  random rows per microphone, repeated for all six tokens and unknown
  (14,336 requested bouts). Reset the same batch seed at each token,
  keep row order, and log seeds and the checkpoint digest. The four
  microphones contribute equally.
- Downsample to 16 kHz. As in 0326 find isolated calls, use up to the
  three strongest by signal above the floor, centre each alone in silence
  and average its BirdNET fingerprints within the bout. Force a guess
  with no confidence cut (0021). Report every request and every failure
  to find an isolated call. No replacement. One bout is one observation.
- **Primary** is the difference in the fraction called West between West
  and East requests, averaging regions equally within each side, then
  averaging microphones equally. Balanced accuracy is 50% plus half
  this difference. Report a paired 95% percentile interval resampling
  complete random rows within pin (all seven requests together), at
  least 5,000 draws. The interval is conditional on this model and judge.
- **Usable control** requires balanced accuracy at least 60% (20 points
  of separation, about a third of 0624's headroom), lower limit above
  55%, positive difference on at least three pins and at least 100
  scored bouts per token per pin. **Detectable only** if the lower
  limit exceeds 50% but it misses the usable bar. Otherwise record a
  null, including any reversal. A sparse cell means insufficient coverage.
  Separately report Interior West against East and against unknown.
  Do not infer success for Interior West from California.
- **Secondary**. Report West votes and mean West probabilities for
  every request, the full six-way confusion matrix with an unknown row,
  and balanced six-region accuracy versus 1/6. Six-way control needs
  at least 25% and a lower limit above chance. Unknown has no correct
  region. Give it each requested label in turn as a no-control baseline.
  No claims about individual regions from the six-way average.
- Check selection by scoring missing bouts at chance, and repeat on
  calls with median American Crow score at least 0.5. As background
  checks, run the call judge on quiet non-call sound from the same
  clips and fit a separate gap judge on 0349's real gap fingerprints.
  Show coverage and compare on the same bouts. A similar shift in the
  gaps, or a shift gone in confident crows, argues against a voice
  interpretation. Even a clean result cannot rule out room acoustics.
- **Memorisation**. Run crowgpt.judge's 8/16/32-frame overlap check
  (first codebook and all codebooks) against actual retained canonical
  training sequences. Compare every generated arm, including unscorable
  bouts, with real American Crow test bouts. Flag any all-codebook
  16-frame copy or a pooled 16-frame coarse hit rate exceeding twice
  the real rate by at least one percentage point. Check a known copy
  as a positive control. A flagged run cannot earn usable control.

The planned verdict stays with this run. Any further analyses or models
will be labelled separately. Examples, if shown, are a small labelled
diagnostic only. Any human grading belongs in a listening pool.
