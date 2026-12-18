# 0384 · Does the bat addressed more often get the longer protest?

During quiet cluster encounters in 0380, the bat that other
individuals addressed more often tended to receive more early
detected voice. This was a secondary check. Test the fixed direction
on two different group compositions. No fit of acoustic parameters.

## Data

Use the same fixed 250 ms timing measurements. Exclude treatments
16 to 20 completely. Take **all** contexts in which we can compare
two recipients in the same treatment, microphone, caller, context,
day and stay/stay outcome. Both animals present before, one label,
positive distinct IDs and sufficient timestamp coverage, as before.
Use the nearest times within 30 minutes, tie breaking by file IDs.
There are 222 such matches across 38 recipient pairs, 16 callers and
46 dates. These are all from treatments 9 and 10, including many
involving adult males 218 and 233. We know the frequencies. Some
individuals also appear later, and some general-context stay records
can occur in the 0375 outcome test. Exclude the latter in a check.

## Main test

Make a prediction for every comparison. Count interactions in
the same treatment, channel and context, from callers **other than
the test caller and both possible recipients**, excluding the
entire test date block and using all otherwise eligible records.
Split the unique comparison dates into five contiguous equal-count
blocks, earliest larger. Assign the longer voice time (total
detector-positive samples within 250 ms from onset) to the recipient
with the higher count. Award half for a tie in count or time.

Average first within each recipient pair and then over all distinct
pairs. Report the pooled and equal-caller checks. Resample seven-day
blocks (starting on the first day) 20,000 times, recomputing interaction
counts, excluding the original analysis block for each test date.
Include weeks with eligible observations but no comparison in the
bootstrap. Average over pairs with positive weight. Also resample
dates holding predictions fixed. Test using 19,999 synchronized
date flips of the duration differences, recomputing the test score.
Check 19,999 permutations of the duration measurements over unique
selected files within date, context, caller and channel, consistently
reusing each shuffled result. These diagnostics require exchangeable
records or sign symmetry conditional on observed participation.
Report number of ties, unique files, dates and pairs, and missing
support. The main target is 55% or higher with both p values at
most .05 and the seven-day interval above half.

## Checks

Break out results by context, treatment and number of interactions.
Remove 218 and 233 as recipients, and separately require same-sex
recipients with known sex. Remove the records in the earlier departure
test from both counts and comparisons. Keep the preselected matches,
dropping any invalid pair. Require gaps of 5 s or more and separately
gaps of 5 minutes or less. Use strictly earlier blocks for counting,
reporting only trials where some count information is available.
Compare the first detected pulse alone and the clock order in place of
total voice time.

A positive result could be caused by the recipients' own behavior or
recording biases. This is about directed social encounters rated on
video. The interaction numbers are not measures of dominance or
affiliation. The study does not randomize which animal was approached
or which call was recorded.
