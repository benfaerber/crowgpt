# Fixed before measuring 0241 modulation

The sole validation target on the second set is rank above 0.5
for the following score. Success needs at least ten uploader groups
and a one-sided uploader sign-flip p < .05 on rank minus 0.5.
This assumes symmetric errors. Also report the sign count and
a percentile interval resampling uploader means. This is a new
question on previously used videos, with marks frozen in visual.json.

* Use the first and last frame boundaries of the merged I intervals.
  Keep centers inside these and inside a D active interval. Controls
  are other active centers in the same clip, more than 320 ms beyond
  the edge of **any** I, T or O. Keep every clip with audio and at
  least three centers per side. Use contrast.groups defaults.
* Use warble.py unchanged at 50 ms steps with a 640 ms window and
  the recorded stream offset. Add return + pitch_ratio + bands_ratio
  with unit weights. The first compares 70 vs 150 ms changes in
  spectral shape. The other two measure the share of 1–20 Hz modulation
  energy between 5 and 10 Hz in a pitch estimate and two amplitude
  bands. All three looked promising in 0238 after exploring 41 features.
* Within clip, rank is the fraction of all contact vs control pairs
  with a larger score during contact, ties half. Average equally across
  clips per uploader, then equally across uploaders. Neither frames
  nor events are replicates. There is no exclusion for speed, timing
  quality, sound quality, evidence of food or homogeneity of soundtrack.

## Descriptive checks only

Compare components, amplitude, generic crow and 0242 begging. Check
pairs matched within 1 dB, on begging and on both. Also match within
300 ms of time left in the current display or on the preceding 640 ms
of activity. Examine above-floor windows, and contrast separately with
inactive periods. Report the same active interval only, first and last
400 ms, central contacts, preceding and following 1.5 s, 600 ms guard,
150 and 320 ms inside active spans, cleaner clock subset, possible
object subset, T and O, I+T, old marks and offsets from −1.5 to +1.5 s.
A rising score in silence, at arbitrary display endings or far from
the mark would weaken the interpretation even if the test succeeds.
No validation claim about other tests or about a diagnostic sound of
feeding. No threshold chosen using 0241.
