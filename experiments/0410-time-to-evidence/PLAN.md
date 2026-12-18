# 0410 · How long do we need to listen?

0397 used entire sessions. For a shorter recording, making a
direction choice and establishing a positive response are different
tasks. This is a follow-up on known results. Build a conservative
summary to try unchanged on other recordings.

## Two tasks

Given a pair of streams with one fixed recording, choose the
listening side using the difference of the two excesses, exactly
as in 0397. Compare to the simple count of all cross-side replies,
including before long runs. Show availability at 1 and 25 matched
starts in each direction, counting ties as half. The primary
comparison is recording-level mean accuracy for natural sequences
using one-hour windows and at least 25 starts each. Seek ≥80% with
≥8 represented recipients. Report what proportion of blocks and
sessions were eligible. Do not silently discard blocks that
contain no calls.

Separately classify each direction as having sustained positive
evidence only if there are ≥25 matched starts across at least
eight different five-minute blocks and the one-sided 97.5% lower
limit from a delete-one-block jackknife with Student t critical
value exceeds zero. This is a practical diagnostic with
approximate uncertainty and a deliberately high evidence bar.
Delete a block's contributions to the mean, leaving control matches
unchanged. A block containing only zeros still counts. Blocks
cannot establish subject-level uncertainty. Absence of evidence is
inconclusive. We know the playback cannot hear, so use its flag
as a false positive check.

Before extrapolating, seek the following on **whole** sessions.

- Both directions flagged for ≥80% of the 14 later live pairs.
- At most 2 of all 45 passive playbacks flagged in the impossible
  direction and at most 2 of 28 swapped directions positive.
- At least 10 of 15 natural replay sessions with just the listener
  flagged. Require all three for calling the diagnostic promising.

## Scope

Use 0396 continuous segments, and 0400 swapped channel pairs as a
negative control. A segment extends from its first through last
start, with no claim of coverage outside those boundaries.
Unobserved gaps never count as silence. Split each segment from
its first start into non-overlapping complete 1, 5, 15, 30, 60,
120, 240 and 480 minute windows. Recompute comparisons entirely
within each window. Include whole sessions separately with all
segments and partial blocks. Keep the earlier live and interactive
conditions as context and report per-session counts for the whole
sessions. Summarize window proportions within recording before
averaging eligible recordings. Reused animals, stimuli and
overlapping time scales preclude independent-window inference.
