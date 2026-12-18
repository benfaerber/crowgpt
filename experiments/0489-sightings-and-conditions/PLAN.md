# 0489 · Can the recording conditions account for the sightings?

[0488](../0488-who-was-in-view) found that male chaffinch
rain calls and female sightings went together on visits with
simulated predators, more consistently than in wild observations.
This is a follow-up on the same records. We have seen the
main results and the fitted directions originally reported by
the study.

**Two predator visits.** Independently pair the outcomes in
each territory using the alternative identifiers in the trial
table. Without retaining location information, check that these
produce the same pairs. When only one of the predator visits
elicited a call, ask whether a female was seen on that visit,
whether it was closer to the speaker, quieter, earlier after
sunrise, or first. Compare under all 792 reallocations with the
same number of responses by territory and stimulus. Also hold
the number of times the quieter or closer visit got the response
fixed, singly and together. Use a pooled within-territory
conditional logistic model with stimulus, ambient noise, initial
distance and time after sunrise. Measure whether adding sighting
information improves prediction of **which** visit got a response
when leaving out that territory. The visibility is measured during
the trial, so this comparison can never establish the direction of
causation. Report each leave-one-out case and how the exact
coincidence changes if **one** visibility tag or response is wrong.

**Natural observations.** The binary version in 0488 discards
how much of the time a female was visible. Keep the sighting
fraction and compare it between rain-calling and silent blocks
in the same session, conditioning on total calling blocks with
any predator detection across sessions. Do the converse for
predator fractions. Repeat for the subset with four blocks per
session. Fit a second predictive check, conditioning on the total
number of calls-positive blocks in each session. Predict their
assignment with time of day, predator fraction and singing male
fraction with/without female fraction. Hold out **all sessions
of one territory** at a time. Apply the same penalty throughout,
one unit of ridge precision on coefficients per training standard
deviation. Note any loss of support. Five territories cannot
establish a population rate.

**Fraction test.** Simulate uniform binary tables under the
fixed margins using the exact number of compatible completions.
Use 99,999 draws and the positive tail with one added to both
counts. Check a synthetic small case against enumeration and
the binary version against 0488.
