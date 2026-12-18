# 0371 · Can a rule learned from heard predators recognize seen ones?

The alarm study on wild Steller's jays has a useful feature. The
researchers, independently of the calls, controlled which species
appeared as a model or a sound. The publication reports average
stimulus and modality effects. We ask about prediction across
modalities and locations. We know the study abstract, the first
few rows, the treatment design, sample sizes and missingness.
Fix the following analysis before scoring any predictions.

## Inputs

Use the two period summaries of each experimental exposure. The
only four primary inputs are log(1 + x) of the reported Wah and Wek
totals during exposure and afterwards. Never feed identifiers,
species, cue type, imitation, foraging latency, recording dates or
the stimulus recordings themselves to the decoder. These are
**observed flock response summaries**, not raw audio.

A block is house × state × replicate × year × field season × cue.
Require both periods for each of SSHA, NOPO, NOGO and TOSO. Two
incomplete acoustic blocks are omitted. RTHA is missing from visual
exposures and stays out of the transfer study. Train only on **acoustic**
exposures after excluding **every house code in the visual set**.
Test on the nine visual blocks across eight sites. Follow the printed
house keys without trying to reconcile the separate latency table.

## Two questions

1. **Raptor or comparison bird?** Use the three raptors against TOSO.
   Regress the binary label on the four features. Within each visual
   block, does the learned raptor score put each raptor response above
   the one to the comparison bird?
2. **Which raptor?** Omit TOSO entirely. Regress the three indicators
   on the four features. For each unordered pair of raptor species
   within a visual block, does the rule assign their two responses
   correctly? Compare the sum of the two corresponding scores with
   the sum under a swap. Score ties as half. All scores are relative
   to other treatments. Also report unconstrained first choices on
   individual raptor trials.

Fit ridge regression with the same rule throughout. Center both inputs
and targets within training blocks, standardize features by their
pooled within-block RMS and use a penalty of 0.25 on squared
coefficients against the weighted **mean** squared error. Each
training house, block within house and trial within block gets equal
weight at its level. The test scores do not need test-set means.
Use the training intercept for absolute first choices.

Average all three comparisons, then blocks within site and then
sites equally. Chance is half. Compute the exact upper tail
conditionally on the trained scores by choosing any one comparison
bird (four choices) or any assignment of the three raptors (six
choices) at each visual site. Use the same reassignment in both
replicates of a repeated site. The reference requires exchangeability
under a null of no treatment information. Report both p values,
Holm correction, a 20,000-draw site interval and each site score.
The resamples fix the acoustic fit. Also refit under a bootstrap of
the acoustic houses to assess dependence on that training sample.
Count a task as passing if its score reaches 65%, its fixed-fit site
interval excludes chance and its adjusted p is at most .05.

## Sensitivity

Report separately:

- Counts during only, after only, identity of the call removed
  (sum the two rates), and presence of any call by type and period.
- Add element counts, lengths and intervals to the totals, imputing
  missing measures by their training means before block centering.
  Include a presence-of-measurements control. Do not use the ratio
  fields or the named raptor mimic variable.
- Reverse the transfer using exactly the same disjoint houses.
  Compare within-modality leave-one-house-out performance and
  contrasts between each pair of named raptors.
- Compare only cases with a nonzero call total in **both** trials.
  Excluding silence after learning the rule changes the population.

The rate difference can reflect the number of jays, presence of
silence, arousal or experimental procedures. Success could support
a context classifier for a matched group of trials. It cannot
identify which sound another jay uses or what it understands.
