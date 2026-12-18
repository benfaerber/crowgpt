# 0443 · Has this nest been heard before?

In 0442 we will score identification among known nests. Here
address a second problem **before seeing those scores**. At each
new date in a wild colony, which of the recorded callers were
also recorded on an earlier date? The field listener cannot
assume all birds it hears were present before.

* Accumulate all previous days in the colony. For the new day,
  take every named bird as a query. Compare one call at a time
  to all the previous birds' labeled examples. Train 0343's
  spectral and embedding classifier on all the previous dates.
  Use the maximum class probability, with no knowledge of how
  many identities recur. Do not update within a day.
* Primary. On each date where both previously heard and new
  nests are recorded, pair each returning nest with every new
  nest. Count how often the returning bird's **first marked
  call** has higher maximum probability, half for ties.
  Average within date, then across eligible dates within site,
  then equally over the two sites. Seek ≥65% and p ≤.05
  under 19,999 reassignments of returning status within date,
  keeping the two class sizes fixed. Conditional description,
  since histories and sites are reused.
* A high score for the wrong template is an error in identity,
  even if return status is right. Report true matches, false
  confidence, and how often the same procedure using only
  intensity, channel, duration or background sound works.
  Show mean over calls and the maximum and median probability
  over each bird-day as diagnostics. Those require grouping.
* Try a second score with no probabilities. Compare each
  call to the nearest mean feature vector of a known bird in
  the standardized space used by the classifier. Score negative
  Euclidean distance. Show distributions of error, sensitivity
  to requiring a minimum number of enrollment calls, and a
  single global threshold of .5 on the first score.
  No tuning on this collection and no claim of inferring
  whether the actual bird is unfamiliar to the flock.
