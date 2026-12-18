# 0372 · Is the jay call contrast mirrored in feeding behaviour?

The strongest single clue in 0371 was how many wah calls were
reported **during exposure**. Before attaching a risk meaning to
that association, compare it with a measured action. The time to
resume foraging is published in a different table. Both the article
and 0371 suggest effects of treatment and detection modality.

We have inspected the keys, row counts, marginal distribution,
missingness and a few initial rows of the latency table. We know
its author-reported raptor comparisons. We have not compared
latency between Wah and Wek or linked the rate and latency values.
The two analyses here are planned follow-ups to 0371. The rate
choice was informed by the earlier answers.

## Two tests

**Auditory rows coded Wah versus Wek.** These additional stimulus
codes in the latency data are not predator exposures in the call
summary table. The original abstract and archive note available
to us do not document how these stimuli were made. Use only the
codes as recorded. Do not infer what Amp means, who gave the
stimulus, treatment randomization or correspondence to a specific
intensity of natural calling.

Use the unique Wah and Wek rows of an auditory block with the same
house, state, replicate and printed field season, excluding missing
latencies. Does Wah have the longer wait? Score ties half. Average
within house and then houses equally. Enumerate all swaps of the
two labels, sharing a swap between replicates of each house.
Show exact upper tail and a 95% site bootstrap interval. Report
the median and mean paired differences, results by state,
wins, ties and losses, and sensitivities to removing the field
season requirement, capping at 420 s and removing waits of at
least 420 s. A repeated latency value need not imply censoring.

**Do the wah totals and latency covary beyond species and site?**
Use the three raptor species present in both modalities in 0371.
The printed field season is inconsistent between tables. Use
only records with a unique join on house, state, replicate, cue,
stimulus and exemplar in both tables. Never infer a key
correction. Require all three latencies in a block. Use only the
lowest numbered eligible replicate per site and modality. Check
what happens if we also require identical field season.

Within block, make three species contrasts on log(1 + wah total
during) and on log(1 + reported latency in seconds). For each
contrast across two sites, score whether the site with the larger
rate contrast also has the larger latency contrast. Ties half.
This removes additive site and stimulus effects on each log scale.
Compare sites **within modality and state**. Pool eligible site
pairs equally. For the null, shuffle the entire latency profiles
among sites of the same modality and state, 19,999 times, upper
tail with plus-one correction. Resample houses 20,000 times,
keeping repeated houses together across modalities and omitting
self comparisons. Profiles need to be exchangeable within stratum.

Report the simpler within-site ranking without removing species,
results by modality, and comparisons using untransformed values,
the Wek total, and the wah total after presentation. These are
secondary. Also assess the within-raptor ranking of latency by wah
totals measured at **different** sites using the modality-specific
mean among other houses.

Correct the two primary upper tails by Holm. Require adjusted
p ≤ .05, a score at least 60%, a site interval excluding 50%
and at least eight houses contributing for a positive result.
If either test is infeasible keep its place in the family with
p = 1. Both are tests of associations in existing data. Even a
positive result would leave the direction of causation, the
role of the number of birds present, and any literal meaning open.
