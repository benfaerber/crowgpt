# 0380 · Which listener gets the longer sound?

The original [pilot](../../batgpt/experiments/0001-names/README.md)
found longer early voice towards one of two male bats. Will a rule
based on duration alone work across **every pair of listeners** in a
different group of five Egyptian fruit bats? Can another caller's
experience tell us which of two possible recipients a call was aimed
at? No assumption that the sound comes entirely from the named caller.

## Selection before viewing scores

Use the other five-bat group in treatment 17, channel 1. Its members
are disjoint from the pilot's five. Same context (12, sleep cluster).
All have been separated from their mothers and brought together.
One annotation in the file. Known distinct caller and recipient,
both present before and both stay after, at least 250 ms available
in the annotation starting at the first intersecting automatic voice
mark. As in the pilot, within each date and caller take the closest
pair of times for each pair of listeners, no more than 30 minutes
apart. Sort ties by file ID first for the lower numbered recipient
then the higher. Use the intersection of the detected spans with the
annotation, one-based inclusive indices.

All ten pairs have support from the other three callers. We have
counted eligibility and inspected encounter frequencies, but have
not tested the acoustic differences or seen any scores here.
The selected comparisons include 960 distinct files. Files can be
shared across comparisons and across analysis windows. No pooling
with the pilot. Whether the individuals were recipients of more
recorded calls could have a simpler explanation than a vocal label.

## Frozen main rule

1. Use the number of samples marked as voice in the first 250 ms.
   Subtract the higher ID recipient's value from the lower one's in
   each comparison. Dates split into five consecutive blocks of equal
   numbers of unique comparison dates, earliest larger. Train on
   the **same pair of recipients**, other callers, other blocks.
   Require at least five training comparisons. No test caller in
   training in any role.
2. If the training differences average positive, predict that the
   longer sound in the test comparison was directed to the lower
   ID. Reverse the direction for negative. A zero prediction or tied
   durations get half. Average over all scored comparisons per
   recipient pair and then equally over pairs. We will also report
   equal weighting of callers within each pair and pooled accuracy.
3. Two null checks, each redoing training for 9,999 replicates. First
   reverse signs for all training and test differences sharing a date,
   preserving all synchronized changes. Second permute measurements
   among the selected distinct recordings within caller and day.
   Reuse each reassignment everywhere that file contributes. The
   nulls assume joint sign symmetry by date or exchangeability of
   measurements within caller-day conditional on selection.
4. Refit with 10,000 multinomial resamples of dates and separately
   with 10,000 resamples of seven-day calendar blocks anchored to the
   first date. Keep original fold membership and eligibility. A zero
   mass of training observations gives a tie. Average over supported
   pairs per draw and report missing support. To call this a
   generalizing result require at least 55%, six of ten pairs above
   half, both upper tails at most .05 and a week interval above half.

## Secondary checks

- Refit on earlier blocks alone. Restrict to at least five seconds
  between recordings, and separately take engagements no more than
  five minutes apart. Repeat for the first marked segment, capped at
  250 ms. Report clock differences as an input control. Remove
  every recipient in turn.
- Does simply counting how many **all eligible** interactions are
  directed to each recipient by other callers outside the test block
  predict who gets the longer sound? For this count exclude both
  recipients as callers. Compare with the planned method. Test on
  the comparisons where this alternative disagrees with it.
- Describe the same test for the original five-bat group, treatment
  16, channel 5. Repeat excluding comparisons involving the original
  208/221 pair. It is development data. As an additional check apply
  duration directions learned in 16 and 17 to later regroupings
  (18 channel 5, 19 and 20 channel 1), requiring that the **caller is
  from outside** the original five. Report the small support.

An association would be consistent with differences in protest
intensity, behavior of particular recipients or location. Unknown
sex of three of the five animals precludes a same-sex interpretation.
Detection can depend on sound outside the window. No playback,
behavioral intervention or claim of naming.
