# 0343 · Do the social links survive hiding test caller identities?

0340 used observers' identifications. The danger is that recognizing a
familiar bird beside another could help an observer label an uncertain
sound. Attempt a partial check by recovering the identities of both
birds acoustically. Hold out each entire date. Keep all test labels
out of fitting, including for preprocessing. Use the existing subset
of 2020 and 2022 recordings with audio. The relationships and timing
results are known, the voice result on these exchanges is not.

Use the annotated boundaries, restricting to named calls fully separated
from all other labels by at least 50 ms on both sides, lasting between
80 ms and 2 s. Predict each identity separately from the isolated,
level-normalized waveform of that call, with no location, absolute time,
previous call, other birds, sex or behavioural notes. Train on other
dates in that colony, with a gap of one second to all other sounds
on each side of training calls. Test additionally with all separated
training examples and with half-second isolation. Calls of unobserved
birds are errors. Include all colony members as candidates when
ranking partner links.

Use a fixed combination of BirdNET embeddings and time-binned log
spectra, standardize in training only, then use a regularized linear
classifier. Use the most likely identity for each call. Score the first
second rule of 0340 on those predicted labels, including potential
false switches within one true bird. Pass requires pooled rank above
0.65 and above chance in both colonies, with a high-side graph
permutation p below 0.05. Show per-bird, per-date and all-sex top
choices. Test the other two timing rules descriptively.

Compare the ranking with original labels on the eligible subset.
Measure identity accuracy overall and at switches, including both
members correct. Check confidence subsets, false switches, duration
only, microphone/level only, nearby annotated quiet, and isolated
enrolment. Measure the score on a stricter set of calls whose identity
is corroborated by the acoustic model, keeping the selection explicit.
Any later model changes are exploratory.

This addresses a limited type of observer dependence. It retains
selection and boundary annotation, learns from the same project and
could hear position, acoustics or a nearby unmarked bird. A successful
test is not independent field identification, localization or translation.
