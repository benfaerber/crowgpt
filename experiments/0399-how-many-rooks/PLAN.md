# 0399 · Remove the number of names

So far our best results require both the observer's interval and the
number of birds. Keep the interval, using all 0373 examples. The
task is to supply the whole set, identities **and number**, given
at least two names. Overall successes with known sizes and repeated
pair comparisons are already known. No fitted size model has scored
these dates.

## Fixed comparisons

1. Take the two highest 0362 mixture outputs every time.
2. Predict the size from log duration and an indicator for the smaller
   roster. Score the top names from the same network at that size.
3. Include acoustic evidence. In addition to the previous predictors
   use the top six mixture logits and the five gaps between them,
   without names or relationship labels. Optionally compare the
   corresponding model trained on single voices as a diagnostic.
4. Give the true size as an aid. This does not bound the other
   models on size prediction, but it does bound exact-set recovery
   using the same name order.

Fit logistic regressions on the original intervals only, one for
each event that the group has at least k members, k from 3 to the
largest size in development (restricted to the available roster).
Scale each column on training data and use unit regularization
strength, no class balancing. Enforce nonincreasing cumulative
probabilities by taking the running minimum. Pick the most probable
size, smaller on ties. No threshold search. The observed first and
last samples used for training the size model have out-of-date-fold
name estimates. At test use the averaged outputs from the frozen
networks as in 0373.

Report exact name sets on the 177 additional marks, exact size,
two versus more balanced accuracy, aggregate name precision and
recall, signed day gains and both colonies. Give each additional
date one vote. Seek ≥5 percentage points over **both** 1 and 2 in
exact set recovery with lower 95% paired date bootstrap bounds >0,
positive gain in each colony and no loss in accuracy for groups of
three or more compared with duration alone. Provide pooled numbers
and a diagnostic with duration removed. Counts and mark boundaries
can reflect the observer and missed birds. No claim about individual
onsets or assigning words.
