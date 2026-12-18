# 0451 · Can we hear a new listener in a new experiment?

Reply timing identified female zebra finches in 0415 at a
70.6% average rank against other candidate names. An unrelated
experiment recorded 12 adult birds on two consecutive playback
days. Their accompanying birds were exchanged. It used three
kinds of social relationship and several playback call types.
The original study reports recognition of mates using latency
and other responses. Here try to identify **the answering bird**
from timing alone, without a single shared call type between
the recordings being compared.

## What is already known

The earlier publication, series design, group sizes, wave
hash overlaps, latency range and sample sizes have been
examined. We have seen the variation in counts of responses
per listener, including omissions and zeros. No rank or profile
has been computed here. Some counts in the other response
table are fractional and cannot be used to reconstruct the
number of individual delays. Only six pairs, tested twice.

1. Check the source checksums, series keys, labels, order,
   audience and coverage against the count table and audio
   inventories. Keep missing stimuli distinct from played
   series without recorded latencies. The supplied delay to
   the first answer at 0–1.5 s is what we have. Continuous
   streams are unavailable. No two-second quiet requirement
   here. Restrict the timing profile to 100–800 ms, including
   the upper endpoint, exactly as in 0415.
2. Use one query per listener and playback type on the second
   day. Pool over all available caller relationships in that
   type. Enroll **all six** of the same sex on day one using
   every other type and no calls of that type. One bird may
   have an entire type missing. Keep the query as a tie if
   it has no usable times. Check that no waveform used for
   enrollment can reappear in the query. Keep all metadata
   and all audio out of the matching formula.
3. Use the 0415 14-bin smoothed square-root profile and
   Euclidean distance without change. Report wins against
   each rival (half for ties), top one, top three and a
   matrix of errors. Average equally over playback types for
   each listener, then equally over listeners within sex,
   then equally over sexes. Primary goal mean rank ≥65% and
   one-sided p ≤.05 over the 720 ways to reassign complete
   pairs on day two (move both sexes together). Show results
   separately by sex and repeat with independent assignments
   by sex. The reference concerns correspondence, conditional
   on exchangeability. Reuse of audience birds, pairings and
   recorded speakers can matter.
4. Compare median delay, number of recorded delays in the
   profile and the fraction of recorded delays in the profile.
   Check reversed days, single types within the same type,
   150–800 and 250–800 ms, 25 and 100 ms bins and support
   with 25 or more measured delays. Enroll on mate responses
   only then test on other callers and vice versa, always
   changing both day and type. Include exchange of audiences
   as a potential source of error. Explicitly report cases
   where a comparator cannot be calculated.
