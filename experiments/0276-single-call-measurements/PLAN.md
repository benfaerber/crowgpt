# Extract short call cores without the context labels

0270 supplies wild Carrion Crow recordings with reconstructed
acoustic boundaries. 0275 supplies accounts of situations in
American Crow recordings. Keep every person in either test apart
from the training labels. Fit no behavioral model here.

* Development recordings are Xeno-canto Carrion and Hooded Crow
  archives with just one of the two selected tags, alarm call or
  flight call. Omit mixed threat and travel tags, song, nocturnal
  flight, begging and positive playback flags. Retain the tagged
  part of 0270 as a separate test, with its strict subset identified.
  Keep out all 0270 recording IDs and the people behind both test
  sets. Group normalized recordists across species. Hash recordings
  by decoded audio for exact duplicates. No tag, text or species
  enters a call vector.
* In automatically scanned files, use at most 90 s from the start.
  Select candidate bursts by the fixed 0139 detector. Use the
  three seconds centered near each burst for a generic crow
  presence check. Require at least .15 confidence in a crow or
  raven, above any non-corvid bird. Where timestamps are available,
  also score the marked spans themselves without this gate.
* Score the strongest 160 ms within a burst, up to six distinct
  bursts per recording. Pad short spans internally and use a
  10 ms taper. Restrict the input to 400–5000 Hz, equalize RMS
  and use a frozen audio encoder with three copies separated
  by silence. Save spectral and duration measurements as checks.
  Make a second encoding of a weak part of the recording with
  identical processing. Report nonoverlap with the selected sound.
  Quiet windows may still contain a distant crow.
* Evaluate coverage and how often automatically proposed calls
  overlap the recovered annotations in the time actually annotated.
  These are partial labels. Do not call unmatched detections false
  positives. Report technical losses before looking at any scores.
  The downstream plans in 0277 and 0278 cover actual predictions.
