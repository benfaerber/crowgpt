# 0371 · Can a rule learned on heard predators recognize seen ones?

**Yes for raptor versus comparison bird, unresolved for individual
raptor species.** At eight wild Steller's jay sites, a rule trained
on the response to sound at 13 other sites ranked the response to
a visible raptor above the comparison in **88.5%** of comparisons
with sites weighted equally. One of the two call totals during
the exposure, the **wah**, did nearly as well alone.

[Plan](PLAN.md) · [Scores](results.json) · [Independent recount](audit.json) · [Follow-ups](checks.json)

## What the rule heard

The input is four **flock-level measurements** supplied by the study.
They are the reported totals for wah and wek calls during each
exposure and afterwards. The authors already reported response
differences by stimulus and by how the jays encountered it. The
question here is how much a rule trained on one kind of encounter
can predict about the other in new places.

Each complete experimental block has a comparison treatment (TOSO),
a northern goshawk (NOGO), a northern pygmy owl (NOPO) and a
sharp-shinned hawk (SSHA). RTHA occurs only in the acoustic
condition. The raptor labels come from what the experimenters
presented, independently of the jay calls.

Keep both period rows per treatment, using the house, state,
replicate, year, field season and cue type as the block key.
Of 30 acoustic blocks, 28 are complete over the four treatments.
Remove every house code that also occurs among visual trials.
This leaves 18 training blocks at 13 sites, 72 trials. All nine
visual test blocks at eight sites are complete, 36 trials.
Neither individual jay identities nor raw sound are available here.

## Two tests

| Question | Matched score | 95% site interval | Also refit on resampled training sites | Adjusted p |
|---|---:|---:|---:|---:|
| Raptor versus comparison | **88.5%** | 77.1–96.9% | 67.7–97.9% | .0016 |
| Which of two raptors? | 35.4% | 18.8–52.1% | 12.5–62.5% | .927 |

For the first test compare the learned score of each raptor response
to that of the comparison bird within the same site and replicate.
There were **23 wins, 3 losses and 1 tie**. The tie counts half.
The 27 decisions share only nine comparison trials. Use equal weight
for sites, averaging the two blocks at the one repeated site first.
All eight site scores exceeded half. Every visual trial had at least
one call in the two windows.

| Raptor | Raw wins, half for ties | Matched score, sites equal |
|---|---:|---:|
| Northern goshawk | 9/9 | 100% |
| Northern pygmy owl | 6.5/9 | 71.9% |
| Sharp-shinned hawk | 8/9 | 93.8% |

For the second test omit the comparison bird and learn three
species scores. Compare the total for the true assignment against
swapping any two responses. The two comparisons involving a goshawk
each scored only 18.8%, and the other comparison 68.8%. Single-trial
first guesses identified just six of 27 raptor trials, all sharp-shinned
hawk. A low transfer score on this task cannot establish absence of
species information. Within the visual condition the same procedure
leaving out one house at a time scored 85.4%.

## How to reproduce the main rule on these summaries

Multiply log(1 + reported total) for each of the four measurements
by the corresponding weight. Add the four terms. A positive difference
between two totals of this score favours the first as raptor.

| Input | Weight |
|---|---:|
| Wah during | +0.177853 |
| Wek during | −0.018515 |
| Wah after | +0.036562 |
| Wek after | −0.030862 |

The intercept cancels in comparisons. Scores are relative and can
exceed one. The code uses full precision. Within training blocks,
center both predictors and outcomes, standardize each centered input
and fit ridge regression with penalty 0.25 against the weighted mean
squared error. Equalize sites, blocks within sites and trials within
blocks. No site, exemplar, date, field season or latency enters the
prediction. The absolute prediction uses training means only.

Condition on the trained scores. Reassign the comparison treatment
at each site in all 4⁸ ways, always sharing the assignment between
both replicates at the repeated site. **53 of 65,536** choices scored
at least as high. For the second test permute all three raptor
identities in all 6⁸ ways. Apply Holm correction to the two upper
tails. These are exact counts for the chosen exchangeability model.
They do not verify the original experimental randomization or rule
out stimulus order effects. Intervals use 20,000 site resamples.

An independent reader in [audit.py](audit.py) opens the original
archive, reverses treatment enumeration, fits by augmented least
squares and directly enumerates all 65,536 choices. It checks the
coefficients, raw decisions, site results and primary probability.

## Does this carry over to other versions of the question?

| Test | Raptor versus comparison | Which of two raptors? |
|---|---:|---:|
| During only | 86.5% | 37.5% |
| Afterwards only | 76.0% | 45.8% |
| Sum the two types in each period | 78.1% | 50.0% |
| Presence of each call type only | 67.7% | 56.2% |
| Add element, length and interval summaries | 70.8% | 52.1% |
| Availability of those measurements only | 66.7% | 70.8% |
| Reverse transfer, visual to acoustic | 64.5% | 52.1% |
| Acoustic only, one house out | 63.4% | 61.8% |
| Visual only, one house out | 94.8% | 85.4% |

The primary direction is much easier. Some visual trials elicited
many more wah calls than the acoustic trials. The four coefficients
do not establish that the jays represent a category independently
of stimulus intensity, arousal or the number of birds calling.

### Checks chosen after the first scores

- Simply put the higher wah total during exposure first. This
  scores **85.4%**, compared with 55.2% using the wek total.
- Remove one training site and refit. The main score ranges from
  86.5 to 92.7%. Removing one visual site gives 86.9–91.7%.
  One visual house code differs between the acoustic response and
  latency tables. Dropping both possible codes from the analysis
  gives 91.7%. The primary analysis uses only the response table.
- Exclude the target raptor species from all training inputs and
  compare only its response to the comparison bird at test. Across
  the three refits the mean is 90.6%. The same comparison species
  is always present in training.
- Put a cutoff halfway between the training class means. This
  classifies **23/27** raptor trials and **7/9** comparison trials
  correctly, with 81.2% site-weighted balanced accuracy. The cutoff
  was added afterwards. It needs an independent test before use.

## Reproduce

Use the local [input ledger](../../data/experiments/0371-seen-or-heard/ORIGIN.md).
The tests use artificial four-treatment blocks.

```sh
p=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0371-seen-or-heard
"$p" -m pytest -q "$d"
"$p" "$d/run.py"
"$p" "$d/audit.py"
"$p" "$d/specificity.py"
```

**What changed.** Preserve the two call counts and the exposure
period separately in experimental context comparisons. Start with
the simpler wah rate as a benchmark. A single flock response cannot
be translated into a predator name from these results.
