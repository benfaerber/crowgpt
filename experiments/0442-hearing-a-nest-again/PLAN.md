# 0442 · Can sound match a wild nest on different days?

The original study found individual signatures in a particular
nest call. 0354 could not reliably match wild birds across dates
using the pace of their sequences. What if we hear **one call**
from the later date? Does the sound tell us which of the nests
from the earlier date it came from? This compares to the other
birds actually observed on that earlier day. It uses observers'
nest labels. A persistent location, call context or microphone
could be a sufficient explanation.

## Set before processing the wild sound

The grouping, timing, and durations have already been examined.
We know the 11-date and two-date colonies have 21 and 9 nests
respectively that recur across dates. Treat these as separate
tests. No acoustic parameter selection on either. Captive
recordings, other species and tempo have been studied before.

1. Use the same two sites as 0354, all named calls, the calendar
   day in the filename, site-specific names and tree codes. Check
   date separation, hashes of inputs and extracts, recorder
   format, duplicate waveforms, and alignment in sound. Allow no
   labels on the query day to enter training or threshold setting.
2. For every pair of different dates within site, enroll on the
   **earlier** date. Use the unchanged combination of pretrained
   sound embedding and spectral summary with the classifier of
   0343. Fit on that day alone including nests which do not
   recur. Choose the loudest band-limited channel independently
   per call. Score each call of every nest represented on both
   days. Compare its true score to each competing earlier nest,
   ties half, average within target nest and date pair, then
   within nest across date pairs, then equally over nests. Also
   report first choices, baseline from numbers of candidates,
   performance on new nests forced to choose, and the reverse
   direction as a check.
3. Seek ≥70% mean rank and p ≤.05 separately in **both** sites.
   Reassign identities to whole groups of calls within each
   date, preserving the set present, chronology and grouping.
   Keep enrollment and query labels consistent under each
   reassignment, including when a date is used on both sides.
   19,999 shuffles and one-sided inclusive tail, with the
   unshuffled arrangement included. This is a correspondence
   reference, conditional on interchangeability. Days share
   birds and nests are spatially clustered.
4. Repeat with just duration, channel and level, unmarked 160 ms
   sound from the same channel, embedding or spectrum alone,
   a fixed channel and a central 200 ms window. Check same
   tree competitors, rivals on both dates, the first call
   only, three or more enrollment examples, and whether an
   earlier nest can be matched by **one** enrollment example.
   Reuse of quiet gaps and unmarked birds in the background
   can affect these controls. The template gets the call
   boundaries and no information about time of day, recording
   order, or where a bird normally sits.
5. Date separation avoids recognizing two contributions to the
   same bout. We cannot distinguish individual from nest site
   conclusively in either colony. Location, orientation and
   observer selection matter. Even a success would still
   require an independent way to decide a caller is new.
