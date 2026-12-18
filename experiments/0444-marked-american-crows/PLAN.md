# 0444 · Do juvenile American crows sound like themselves on a later day?

In 0442 the first wild rook site scored so far gave a mean
rank of 80.6% for wild nests between dates. Nests are fixed in
place. Here use attributed recordings from moving, individually
marked **American crows**. The study of adult caws in this
population previously reported individual information across
bouts. Here ask specifically about young birds that were born
that year, making calls in a single category. Could a listener
distinguish the young of the same sex and territory?

We know recording counts, labels, demographic metadata and prior
results for other tasks including 0236 and 0237. No acoustic
scores have been matched to the new test. The catalog has 225
juvenile begging files and 175 adult ordinary-call files. Age
labels are those in 0236. Territory code is a blocking variable,
not proof of relatedness. No individual codes in outputs.

## Before scoring

* Use the strict 0236 records, including its handling of
  spelling variants. Check decoded hashes, sex, birth cohort,
  territories, sites and single annotations. Use a fixed
  450 ms excerpt at the high-energy position from the 0237
  rule, plus that rule's quieter patch. Compute the identical
  0343 embedding and relative spectral measurements for each.
  One excerpt per recording. No class or identity label may
  influence position or features.
* **Primary**. For each date with at least two callers of the
  same stage and label, train the 0343 classifier with all
  their examples from that date. Test on each later day.
  Use only juvenile begging. Within a test call, compare the
  correct score to a competitor of the same sex and territory
  recorded on the enrollment day. Each rival, file, date
  pair, focal bird and territory gets equal weight at its
  own level, in that order. Expect 8 birds, 17 bird and date
  combinations, four territories. Seek ≥70% and one-sided
  p ≤.05 reassigning **whole birds within date, territory
  and sex**. Apply every reassignment consistently across
  enrollment and test. Enumerate when possible, otherwise
  sample 49,999 plus the original. Retain ties. Show a
  territory-level sign check and the full support.
* Report raw and exact first choices when all birds from
  the training day compete. Check the same published location
  instead of just the territory, sex alone, territory alone,
  the subset where the rival appears on both days, and
  the reverse direction. Show sensitivity to how much material
  was available, the first example alone, and agreement
  between the detected and labeled number of calls (0236).
* Check recording level, file length, quieter patches with
  and without overlap, spectrum only, embedding only, timing
  and first detected call as separate predictors. Repeat
  the comparisons for adult ordinary calls, which include
  previous-year birds. There are few comparable adults.
  Include the alternative of requiring both a matching site
  and different index values in the source table. Index
  numbers recur on different days and need not denote the
  same recording. Dates and labels may select context and
  proximity. No evidence of how real crows use these cues
  follows from a classification test.
