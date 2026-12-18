# 0362 · Train on mixed voices, test on natural overlap

0361 found that the top two choices of a single-voice model often
include one real bird. Can a model trained to detect **two** birds at
once recover more complete pairs? In particular, can it work without
learning **which** birds actually call together?

Development sample is the same 383 real overlaps as 0361. We have
seen those scores. Train on **no** labelled groups. Use the 6,816
single-bird waveforms from 0343. Always leave the test date out,
using the four fixed folds of 0356 and a separate roster per colony.

* Mix two different training callers independently of their social
  relationships. Choose the voices approximately evenly, randomize
  level and delay with partial overlap. Use actual voices cut from
  different events. Include single calls. No training feature includes
  time of day, source ID, filename, microphone number or social group.
  A temporal/spectral convolutional model predicts multiple identities.
  Fit an otherwise comparable model without mixed examples as a control.
* Primary score is exact recovery of the unordered two names, equally
  weighting recording dates. The whole group interval and number of
  callers are still given. Use the strongest channel. Contrast with
  a single-voice network at matched training steps and partitions and
  the strongest-channel broad-enrolment logistic rule of 0361 (that
  model has access to additional training dates). Resample dates within
  each colony. Seek at least five points of improvement over both,
  positive lower date intervals and improvements separately in A and B.
* Report one voice, both voices, true mate versus other overlaps,
  same versus mixed sex, and performance on the original single calls.
  Report the shared-voice swap from 0361. Also check the most confident
  quartile and an average with the original 0361 classifier. Report
  the number of test events missing a voice in training. Present all
  errors, including never-enrolled individuals.
* A separate evaluation on ten previously unheard dates is planned
  in 0358. We already know the study's labels and some descriptive
  counts on those dates. We have not measured their multichannel audio
  or used it to choose architecture or cutoffs. Set everything before
  using the new audio to score any experiment.

Simulated overlapping sources do not include simultaneous changes in
how the birds call. Repeated local noise and room acoustics are likely
to differ between real and simulated overlap. The model is a test
of recognition, not waveform reconstruction or a model of hearing.
