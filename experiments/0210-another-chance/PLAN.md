# Can we trust the next call after an early entry?

Lock the outside-template 0208 model at 0.5. On the contributor-held
0209 same-room test set use each acoustic position once as A and
once as B. Sample one continuing prefix per run with a fixed seed,
and use the last two onsets of that run as a terminal prefix. Move
the second start train to a quarter, half and three quarters of
the projected beat (constrained to 100 ms margins and before any
actual next call). Compare A with exactly the same audio up to the
1.2 s horizon with B shifted to 1.6 s. Include all prefix comparisons
and then those passing the recovered 0197 risk criteria. Require two
successive recovered A onsets within ±100 ms of the two known pre-entry
starts and a detected B within 100 ms of the placed entry in the
early arm. Report a sensitivity requiring B detection in the delayed
arm. Compare eligibility, apparent continuation and timing. Calculate
mean differences in continuation within files then contributors,
with 95% exponential-weight intervals.

Also check against the 0151 detector. These early placements have
not been used for model development. The underlying clips were used
for the 0209 tests and share their limitations. This test is needed
before a change in measured continuation can be interpreted biologically.
