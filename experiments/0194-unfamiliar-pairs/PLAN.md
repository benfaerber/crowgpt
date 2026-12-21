# Can a duet detector work on unfamiliar birds?

Use all five named pairs and their solo controls from 0188–0189.
Hold out a pair and every date in that pair's test recordings.
Use local 0187 peaks without any learned gate (no exposure to held-out
identities). Fit balanced logistic regression C=0.1 with standardized
features on remaining pairs. Primary outcome is mean pair AUC of
spectrum variation plus simple recording cues versus those cues alone
(duration, event count, level spread, largest dB change, longest gap).
Use standard deviation and maximum adjacent change for spectrum,
plus a repeated-voice feature, the best split into two time segments
with at least two events per segment. Include every recording,
coding unavailable variability as zero. Show balanced accuracy,
false positives at 0.5 and equal-pair results, as well as comparisons
matched on exact count, device, site and roughly matched duration
(within a factor 1.5). Descriptive transfer on reused data.
