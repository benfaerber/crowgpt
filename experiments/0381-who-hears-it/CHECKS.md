# Secondary timing check after observing the scores

The spectral primary missed its targets. Of the measurements tested
on all 505 comparisons in 0380 and 0381, the highest score (61.6%)
was obtained with the 13 detector timing measurements. Was that an
unusual outcome after this much exploration?

Freeze a family of all same-sample full-window rules evaluated using
the common folds. Include spectra at 40, 100 and 250 ms, timing,
level, their combination, spectra after removing timing and level,
total positive time, first detection length, clock ordering and the
fixed interaction-frequency rule. Exclude different eligibility
sets including background from this family. No claim of a global
correction across different samples or studies.

1. Test all eleven against a maximum score with synchronized signs
   on comparisons sharing dates, including training and test, 9,999
   draws. Refit all rules. Under these sign reversals the uncentered
   ridge scale, Gram matrix and nuisance regression on differences
   are unchanged, so precompute their linear response to each date.
   The interaction direction uses counts alone and is fixed.
2. As a different diagnostic use 1,999 joint shuffles of timing,
   first length, clock, spectral and level measurements among
   distinct recordings of the same caller on the same day. Reuse
   the permutation across the full family. This is conditional on
   the matches which themselves depend on the clocks. Refit the
   nuisance regression in each training fold. Keep assignments of
   interaction counts fixed. Use both raw and maximum upper tails.
3. For timing, also refit on 10,000 week resamples as in 0381 and
   report comparisons by caller and pair, earlier-only training, a
   five-second minimum and five-minute maximum gap, differences from
   total voice time, and changes when omitting each possible listener.

To flag timing as a lead across these measurements require both
maximum-adjusted p values ≤ .05, refitted week interval above half
and every listener omission above half. Dependence on a handful
of trials, one caller, detector boundaries, shared movement, activity
or position could still account for it. This is a follow-up to an
exploratory high score.
