# 0350 · Is it still the same rook?

After 0343 we know that false switches overwhelm true ones. I also
inspected the distributions of microphone delay changes and level
differences among repeats and switches. They differ, particularly in A.
This is a development exercise with a strict between-colony test. The
underlying data and targets have already been studied.

Use the identical 6,816 separated calls as 0343. Consider every combination
of two starts within one second in the same file. Never give a model
the inter-call gap, location name, date, social group, bird identity,
calling history or observer comments. Train for **same versus different**
on the other colony, entirely different birds, microphones and dates.
Records are shared within combinations. Report performance separately
for both directions of transfer.

Use a shallow histogram gradient booster (100 iterations, 7 leaves,
minimum 15 examples, learning rate .07, L2 1, no early stopping). Inputs
are differences between the two voices (spectrum, embedding, duration)
and change of source (relative channel levels and per-recorder
cross-correlation peak delay and strength). Test those two blocks
separately as well. Use thresholds 0.5 and 0.8 with no tuning and show
precision, recall, area under the ROC and average precision. Refit within
colony leaving one day out as a sensitivity. Report performance by
recording and split by same or different sex, mate status and duration.

Use the combined switch check at 0.5 to filter 0343's putative switches.
Keep the original predicted caller counts for normalization. A useful
filter should halve the fraction of false switches in each colony,
while retaining at least half the correct switches that the original
identity model proposed. Score 0340 partner retrieval with no new fit
of the voices, with true identities and with the alternative, more
inclusive enrolment rule. Test date sensitivity. A good switch detector
can still conflate similar voices and it cannot name a bird.

Any changes made after reading the scores are exploratory. No claim
about a particular bird answering follows from the caller change.
