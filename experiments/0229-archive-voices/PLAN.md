# Listen without requiring a pulse train first

A regularity filter preselects conspicuous, consistently spaced pulses.
For a second search, cache the *existing* 0213 sound encoder on
three-second windows before applying any call-type criteria. Keep all
44,934 previously usable archive files after the 0220 exclusions.
Process the same first 300 seconds. Step by three seconds and align the
last window with the end, zero padding only files shorter than a
window. Store the embeddings, energy, onset times and IDs locally
for later questions about timing within recordings. No training
on newly scored recordings.

Check the integrity of the bank, then rank the recordings with the
frozen American Crow model. Use maximum score. Test against the
distinct 0223 visually compatible and incompatible sets, whose
centering was more favorable, and check the model's maximum location
relative to the independently found pulse times. Count additional
high-scoring *candidates*. A model score alone is insufficient
evidence of a call type.
