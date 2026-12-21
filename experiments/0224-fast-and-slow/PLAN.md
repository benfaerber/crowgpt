# Can one prediction rule handle caws and fast rattles?

Both scales slowed in prior work. Ask if their *amount* of slowing
can be reused. Use the relative error in predicting gaps three
through eight, conditional on a next pulse. A baseline copies
the latest gap. Another uses the mean of the available prefix.
A third uses an exponential average with a 0.65 discount. Fit a
scale-free linear adjustment to the prefix mean from the deviation
of the last and penultimate gaps, number of preceding intervals and
an intercept. Fit twice with equal weight per sequence within file,
file within date or contributor. Develop once on 0173 American Crow
training caws and once on 0216 development rattles. Compare the
forecasts in milliseconds on held caws, remaining Hooded Crow dates,
independently annotated American Crow trains, and visually clear 0223
acoustic candidates. Exclude overlapping recording IDs for transfer
when possible and report separately. Recheck other species and a
late rolling window. Whole-train selection conditions on regularity
and survival. This is an offline timing question.

The key test of shared scaling is whether the caw-trained forecast
improves on the prefix mean for fast rattles on reserved dates, with
support on both additional sets. Require the 95% date- or contributor-
resampled interval above zero. Also compare with the in-domain
model and ask whether its advantage is explained by a fixed bias.
Report uncertainty for differences. An earlier study examined the
average trend in the same recordings, so these are generalization
checks within a known corpus.
