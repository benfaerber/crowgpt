# 0340 · Can the timing of calls identify social partners?

Local analysis plan, 17 December 2026. The question follows 0328. Its
opening-only comparison was noisy and used inferred companions. Before
making any pair timing matrix here I read that result, the counts by
date, bird and type, some example rows, and the study's independently
tabulated mate assignments. This is a new analysis of previously examined
records. The assignments come from the same study as the sound labels.

## Target

Use every unordered pair within each documented pair or triad in Table
S1, checked against Figure S5. Use colony A in 2020 and B in 2022.
There are nine links in A and two in B, including same-sex links.
One bird changed partners during 2021. Exclude that year in the main
test. Report the fixed links in 2021 separately, omitting all comparisons
involving the bird that changed partners. We know little about precisely
when the change happened.

## Readouts fixed before scoring

Use all named non-song calls, with no restriction to a quiet opening or
the next bird. Use *only starts*, so a long call, a chorus label or
truncation of an offset cannot define the reply window. Count all
cross-bird pairs in the same file with absolute lag at most t seconds.
Let C(t) be this count, N and M the two birds' total numbers of calls.

1. Close in time — C(1) / sqrt(N M).
2. Active together over a longer stretch — [C(12) − C(2)] / sqrt(N M).
3. Specific to the first second — [C(1) + 1] / [1 + (C(12) − C(2))/10].
   The extra count shrinks sparse contrasts towards 1. This compares
   equal lag widths, with a one-second buffer.

The one-second scale is from the opening histogram in 0328. No pitch,
sound level, name features, observer comments, proximity codes or
training. Missing evidence for either bird gives a tied no-evidence
score of zero for the first two and one for the third.

For each focal bird compare the score of each mate against every other
nonmate of that mate's sex in the same colony, excluding self. Give
half credit for ties, average over alternatives, then over mates of
that focal, then over paired focal birds. The primary statistic pools
the two colonies by number of paired focal birds. Print each separately.
Also report fractions ranked first and all-sex rankings. These are
comparisons with known alternatives, not a claim of full identification.

## Inference

Randomly relabel the entire partner graph within colony and sex,
preserving its topology, the time series and each bird's own history.
Use 99,999 or more random permutations with a plus-one correction.
Test high scores only. Apply Holm correction over the three pooled
tests at 0.05. Report all three even if none pass. Require a score
of at least 0.65 pooled and above 0.50 in each colony to call one a
promising association. Report sensitivity to resampling dates within
colonies and to removing one social unit at a time. The graph null
assumes exchangeability within sex and colony. Age, kinship, location,
shared activities, visibility and labelling accuracy can violate it.
Date intervals condition on this particular set of rooks.

## Checks

* Validate hand calculations with toy schedules, tied ranks, triads and
  wholly silent birds. Verify a null has mean 0.5 over a small graph.
* Repeat with at most one coincidence per direction per second per bird,
  with calls after five seconds without that bird calling, and without
  onset lags under 100 ms. Check adjacent named non-overlapping switches
  within 500 ms of offset, keeping intervening labels as barriers.
* Compare raw counts, number of days heard together and call rates alone.
  Give results with every other date held apart and for each colony.
* A partner effect at both time scales may simply reflect shared activity
  or location. Only test 3 bears directly on finer coordination, and even
  that cannot show that one sound caused another. A link cannot establish
  address, intent or a word meaning. Keep later checks exploratory.
