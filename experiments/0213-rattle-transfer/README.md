# 0213 · An ear for rattles across two species

[Plan](PLAN.md) · [Training](training.json) · [Results](results.json) · [Reproduction](../0228-hear-the-rattle/README.md)

A classifier trained on American Crow audio picked the Hooded Crow file
described as containing a rattle **95.2%** of the time against comparisons
matched on date, site, recording device and duration. This averages
within a description and then within each date. The date-weighted 95%
interval was 88.9–98.8%. Of 104 eligible positive files, 71 had a match
on 49 dates, with 182 distinct comparison files. The controls can include
unmentioned rattles.

Pool the 0109 labels in three-second BirdNET windows, using the positive
label if any marked start in that window is a rattle. Two files lacked
the required species match. The resulting 2,156 windows from 1,187 files
included 463 positives. A standardized balanced logistic regression
scored the other species with no further fitting. Take the maximum of
overlapping windows within each of the 3,179 recordings. Remove duplicate
decoded audio and exclude files longer than 180 s from the main contrast.

| Score used to rank | Matched wins |
|---|---:|
| Maximum rattle score | 95.2% |
| Mean rattle score | 91.6% |
| Score of the quietest window | 83.4% |
| Maximum energy | 32.1% |
| Duration | 50.2% |

The improvement over the quietest window was 11.8 percentage points
(4.4–21.0). Even a quiet window can include a call, particularly in a
short file. All Hooded Crow descriptions come from one observer. A
description labels a recording, with no guarantee about exact timing.
The development and reserved dates below were assigned by a fixed hash
before acoustic inspection. This transfer test used both halves.

**What changed.** Look for physical components in the raw audio. Test
what the model responds to with timing edits in 0221.
