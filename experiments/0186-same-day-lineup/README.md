# 0186 · Can we assign two same-sex callers on the same day?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

For each pair of names with matching site, device, sex and date,
train on other dates at that site and device. Average scores within
each bird-day, then ask which belongs to the first name. The binary
class here encodes the candidate name. Both candidates have the same
recorded sex.

Only nine dates qualify. Broad spectrum ranked eight correctly and
quiet audio seven. Matching call count leaves only three. Allowing
14 days between targets and withholding both dates gives 136 comparisons
on 125 date pairs. Average rank accuracy was 86.4% against 75.5% for
quiet audio, falling to 79.7% versus 71.0% when training within
one year of both dates. Names and dates recur across comparisons.

**What changed.** These clips support a small benchmark. They cannot resolve whether the model recognizes a particular individual independently of where it calls.
