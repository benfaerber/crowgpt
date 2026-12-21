# An earlier decision on a less selected sample

Use all 0143 American Crow candidates through onset +142 ms on decoded
16 kHz audio. Estimate whether there is no detected onset within 1.3 s
of the current onset. Keep the 0143 split, its level, ordinal and timing
features and the preceding two pulses. Compare adding short-window spectral
features after controlling for energy and envelope, with the same scoring
as 0153. Secondary checks include a longer horizon, a more sensitive
detector, within-file comparisons, recovered audio and video. Check
spectral novelty relative to the last two pulses and whether background
or changing sources could explain the result. Verify prefixes by truncation.

## Follow-up after seeing primary results

The envelope model beat the 0143 timing and level baseline, while the
spectral gain was uncertain. Separate previous-vs-current envelope, signed
level vs absolute variation, and shape. Keep all models at C=.03. For an
interpretable diagnostic, take the strongest single cue in the development
data by absolute departure from chance in same-file, same-position
comparisons with both intervals matched to 50 ms. Verify its direction in
the previously studied test set, strong crow windows (confidence at least
.8 at all three pulses), alternate horizon, recovered and video. Compare
the pulse model and that same cue on clean, isolated 0153 sequences. All
these follow-ups are exploratory.

## Is change specific to the latest pulse?

The envelope gain was concentrated in absolute differences. Look at the
mean standardized absolute deviation of the six relative envelope measures
from the average of the other two pulses. Exclude level. Standardize with
development pulse standard deviations. Report quartiles defined on train,
including equal-recordist proportions, and matched tests. Compare the
latest pulse to the earlier two as a negative control by rotating which
pulse is scored, with the same feature scale. Predict from mean disorder
of all three vs latest deviation beyond that disorder. Repeat across
samples. This is a post-hoc mechanism check.
