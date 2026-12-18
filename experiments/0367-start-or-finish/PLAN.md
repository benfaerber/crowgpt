# 0367 · Does a second bird time its call to the start or the finish?

An onset-to-onset interval has to exceed the first call's duration
whenever we insist on nonoverlap. A regression of that interval on
duration could therefore suggest end timing even for a perfect start
clock. Test this geometry explicitly. Earlier work in 0328 and
0350–0355 inspected the lag distributions. We have not fit competing
clocks or tried this duration-swap statistic on the rook data.

Use all marked 2020 and 2022 recordings. The unit is two consecutive
individually named non-song calls of different birds. Both must be
80–1,250 ms long and clear of other annotations. Require a gap of at
least 50 ms and the second start within two seconds of the first. No
intervening vocalization, song, ignored time or other label. Use integer
microseconds.

Let D be first duration, G the silent gap and L = D + G. The silent gap
is defined by the marks. An observer may have missed unmarked sounds.

## Conditional clock comparison

Hold the first caller, next caller and recording fixed. Under a **start**
clock D and L would be independent within this stratum apart from the
overlap rule. Randomly assign the observed durations to the observed L
values subject to D + 50 ms ≤ L. Assign to shortest L first, uniformly
over all remaining feasible durations. The allowable sets are nested,
so this samples every feasible assignment with equal probability. Use
9,999 assignments and add one to numerator and denominator for p.

For a pair of consecutive-call observations, compare their durations
only when they differ by at least 50 ms and **both** durations could fit
**both** L values. Is the longer first call associated with the later
next start? Give half credit for ties. Weight each comparison by
1/(n − 1) for n observations in its ordered-bird and file stratum.
Take the ratio of weighted wins to weights, 50% if there is no
information. Recompute eligibility on each draw.

A **finish** clock would make D and G independent within the allowed
window. Apply the analogous constrained swap with longest G first
and D + G ≤ 2 s. Compare D with G when both allocations fit. Report
both rank scores, two-sided tests, Holm correction across the two main
p values and intervals by resampling whole dates within colony. Use
all files, retaining repeated pairs, and report the number of birds,
dyads, dates and observations actually informing the comparisons.

## Prediction on other dates

Fit a conditional distribution over gaps, given D and the allowed
window. Compare log probability for a smooth density anchored on L and
a smooth density anchored on G. Use the same bins (10 ms), smoothness
penalty and degrees of freedom. Normalize over the permitted times for
each D in **both** fitting and scoring. Fit separately by colony on all
other dates, then score the whole held-out date. Include all eligible
events even if their dyad never repeated. Report mean bits per event
and a stratified 95% date interval for the gain of the finish clock.
As a sensitivity compare intermediate clocks shifting the origin by
25%, 50% and 75% of D, and training on the other colony only.

Prefer a clock only if the **other** clock fails the corrected rank
test (p ≤ .05), the preferred one is not rejected, and it has held-out
advantage at least .02 bits with a positive lower date bound and gains
in each colony. Report mixed or unresolved findings explicitly. Include
a demonstration on synthetic data with known clocks and the same
truncation. Describe same-bird repetitions, reversed order (end-to-end
interval using the follower's duration), mate versus nonmate and
0 or 100 ms guard as secondary checks. Use the 2021 labels separately
without assigning the changing partner.

The observations are drawn from continuous activity. The permutation
assumes exchangeability conditional on file and ordered bird pair, which
can fail within bouts. Even a convincing anchor does not establish an
answer, anticipation, a message or the causal direction of control.
