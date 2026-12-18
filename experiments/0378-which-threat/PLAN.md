# 0378 · Will more alarm calls identify a hawk in another corvid?

In 0371 a visible raptor elicited more wah calls than a comparison
bird in most matched Steller's jay trials. Independent Eurasian
magpie trials used taxidermic mounts of a sparrowhawk, fox, polecat
or pigeon. Here we have total chatter counts and durations of clear
calls, with the year and social situation recorded. A warning
against a universal rule is already in the literature. The
published work reports chatter differences especially in pairs
with ground predators, relatively weak responses to an aerial
predator, and cites evidence that some aerial encounters elicit
**shorter** chatters.

We have read that report, file headers and the first three rows, and
counted trials with any or any clear chatter for each treatment.
No rank or duration test here has been scored. The test concerns a
qualitative direction only. No assumption that the two species'
calls are equivalent or have the same meaning.

## Primary tests

1. Among all hawk and pigeon trials, does a **higher number of
   chatters** pick the hawk? Keep trials with zero calls. Count ties
   half. Pool both pigeon model positions in year one. Also check
   the elevated pigeon alone in that year.
2. Among ground predator and hawk trials with a clear individual
   chatter, does a **longer mean duration of clear calls** pick
   the ground predator? Use the total duration of clear single
   chatters divided by the corresponding count. Report coverage
   of all ground predator and hawk trials. This question excludes
   silence and unresolved overlaps by construction.

Compare all cross-treatment pairs within the same year and detailed
social category (single, pair, family or flock). Use each eligible
category equally within its year and weight the two years equally.
Each unit is a trial, even when it has dozens of chatters. Report
results separately by year and category. The year also marks
breeding status. These are not matched territories.

For each test randomly reassign the treatment classes among trials
within year and category, retaining counts, 19,999 times. For a
95% interval resample calendar dates within year 20,000 times,
recomputing all pair weights. Omit cells with no possible contrast
in a draw and report how many draws retained both years. Also report
the interval restricted to draws retaining all observed cells.
Use upper tails, adjust the two planned comparisons by Holm. Seek
a pooled score ≥70%, both years above half, a lower date bound above
half and adjusted p ≤ .05. Model presentation, dates and territories
may be related. These reference distributions are conditional tests
with uncertain independence, not a recreation of allocation.

## Secondary questions

- Ground versus pigeon by count for all birds and for pairs and
  families. Hawk versus pigeon within the latter social categories.
- Ground versus hawk by count using all trials and on the same
  restricted sample as duration. Compare duration restricted to
  at least two clear calls, to count ratios at most two, and to
  comparisons in which the ground predator elicited no more calls.
  Report the gain over count for the duration sample under the
  same date resampling.
- A mean can be unstable for very few calls. Try a trial-level
  score using the log of mean duration and log(1 + count) as
  separate predictors in a logistic model, class weights balanced,
  unit-variance scaling fitted on the other year only and C = 1.
  Compare count alone on the same examples. Do not train on
  individual calls. Report the rank score for each year and their
  equally weighted mean. No location information here supports
  treating different years as completely disjoint sets of birds.

The unit is an experimentally presented threat with a recorded
vocal response. No individual call has a threat meaning established
by these tests. No receiver actions are labelled in this sample.
