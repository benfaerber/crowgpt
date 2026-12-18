# 0361 · Can a listener hear both names in an overlap?

The group marks in 0360 include 383 two-name intervals with local
audio, 160–2,000 ms long and at least 50 ms from every other label
or edge. There are 288 in A and 95 in B. We counted support before
this plan. No group sound has been classified for two identities
yet. The single-call listener in 0356, and the relationship and group
label analyses, used some of the same dates and birds.

For a new recording date, **train only on individually labelled calls**
separated by at least 50 ms on other dates, exactly as in the broader
enrolment of 0343. No list of mates, social graph or pair examples.
Give the listener the marked overlap and the fact it contains two
named birds. Score all candidates in that colony and return two names.
Targets come strictly from 0360. We cannot independently verify the
observer or tell which voice is louder.

* Primary is the two highest probabilities from the multivariate
  voice classifier on the full marked interval, loudest channel as
  in 0343. Score the unordered pair as a hit **only if both are right**.
  Report fractions with zero, one, both, by event and by date. Average
  over dates within colony, then all 17 dates equally. Shuffle the
  two-name sets intact within date 19,999 times. This preserves who
  calls when, down to the date, and all pair frequencies on that date.
  Also show uniform chance, level and duration controls. Check whether
  both birds had training calls. Keep errors on unavailable birds.
* A useful lead needs at least double the within-date shuffle mean
  with one-sided p <= .05, better than shuffle in each colony and a
  positive paired 95% date interval for the advantage over levels and
  duration separately. Separately test how often both names are right
  for actual mates and nonmates, and how many calls are named among
  intervals over 300 ms from everything else.
* Harder comparison. Two overlaps from **the same recording** have one
  bird in common. The others are different. Can we assign those two
  birds to their correct clips? Compare the two possible assignments
  by the sum of log probabilities for the nonshared participants.
  This cancels any fixed preference for one companion of the common
  bird. Average within focal and file, files within focal, then birds.
  Also require matching sex of the two alternatives, and separately
  the same loudest microphone. Show background, level and duration
  checks. Context and position can still give clues.
* Other planned alternatives are the isolated one-second enrolment
  and a multichannel average of the single-call voice probabilities on
  each channel's full interval, first and last 300 ms, weighting all
  views equally. As a background check, use the closest 160 ms with
  no label within 300 ms up to 15 s away, on the same channel. Match
  0343's background classifier and training windows. Never give a model
  the note text or order.

The annotated intervals enclose merged activity. Even a perfect score
would not demonstrate source separation at the instant of overlap,
reciprocity, an intended listener or the meaning of a call.
