# Does an alarm versus flight contrast travel to other recordists?

Use recordings selected in 0276. Compare the tags alarm call and
flight call. They are recording-level descriptions and may be
based on hearing. This stage checks whether a consistent sound
distinction exists between those tags. Use the written accounts
of actual events in 0278 as the separate behavioral check.

Train on eligible Carrion and Hooded Crow recordings outside the
linked material. Average unit-normalized 160 ms audio embeddings
over up to six selected bursts per recording. Normalize that
average. Fit logistic regression, C=2, with equal weight to each
species, class in species, recordist in cell and recording per
recordist, scaled to the number of recordings. Freeze before
testing on the linked wild Carrion Crow calls. No tuning on that
test. Evaluate within training material by six recordist folds
as a diagnostic. The frozen encoder may have seen archive audio
in pretraining. The held-out claim applies to the context model.

Primary tag comparison uses the manually located calls in the
usable 0270 set. Estimate the chance of ranking an alarm-tagged
recording above a flight-tagged one from a different person.
Give each person equal weight within class, then each recording.
Bootstrap recordists jointly over classes. Require at least eight
recordists of each class, .65 ranking and a lower two-sided 95%
bound above .5. Also report the strict portion, marked-seen
recordings, the automatic detector, quiet audio from the same
recordings, duration and rhythm, and which contributors matter.
Weak performance has to be reported whether or not 0278 succeeds.
