# 0251 · The rise across a run did not travel to marked juveniles

In an independent set of American Crow recordings, the juvenile
begging result was **.530** with a one-sided sign-flip p of **.422**.
Three of six territory groups favored a later rise. The bootstrap
interval across territories was .425–.657. There is no consistent
rise here. The fall within a burst merits a different test.

[Plan](PLAN.md) · [Measurement](notes.py) · [Numbers](results.json)

## What was compared

Reuse 0236 records with a single attributable individual code, no
explicit series comments and equal annotated and detected counts.
Use the existing 0139 spans with their frame center offset rounded to
15 ms. A different recording level and call rate motivated removing
the absolute peak limit and taking each file with three or more
measured bursts as a sequence. No learned score or 0246 gap gate
was imposed here. The chosen range and confidence still select the
sounds. Of 33 possible juvenile begging files 31 qualified.

Weight all earlier and later measured pairs equally within each
file, then average files within individual, individuals within
territory, and territories equally. Shift is the average difference
between the last and first halves of the file in Hz, omitting the
middle burst for odd counts. Within is the equivalent change
between halves of a single burst, then averaged up the hierarchy.

| Label | Files | IDs | Territories | Measured / calls | Later higher | Shift | Within |
|---|---:|---:|---:|---:|---:|---:|---:|
| Juvenile begging | 31 | 11 | 6 | 207 / 214 | .530 | +6.1 | −10.5 |
| Juvenile other call | 5 | 4 | 4 | 18 / 18 | .813 | +20.8 | −40.5 |
| Adult other call | 105 | 15 | 6 | 502 / 540 | .449 | −4.1 | −16.6 |

The first row alone is the planned test. Five measured bursts
minimum gave .479 in four territories. Keeping gaps up to .75 s
gave .404 in four. Relaxing count agreement gave .488 in seven.
Confidence above .22 in place of .15 gave .521 and level matching
within 1 dB gave .462. The juvenile ordinary-call result is sparse.

## What is the frequency estimate tracking?

The within-burst result was striking by raw counts. Across all 182
count-matched juvenile begging files, including solitary calls, 307
of 324 bursts with two estimates fell, three tied and 14 rose. Only
324/392 bursts qualified. For adults only 198/674 qualified and 170
fell. Observations come from repeated calls and birds. Weighting by
territory gives a mean change of −20.3 and −22.7 Hz respectively.
The same selection may affect both. A declining contour alone would
be poor evidence of begging.

Autocorrelation constrained to a similar frequency band agrees within
15 Hz on 194 of 207 begging bursts in the primary sample. When allowed
to select a shorter period it agrees on 88, and gives a different value
on **all 502** comparable adult bursts. The 0250 comb ends at 600 Hz.
It can align its even teeth with a 660 Hz call, reporting about 330 Hz.
Some juvenile spectrograms show strong additional bands *between*
these teeth. Others show only weak ones. Treat every number here as
a spacing proxy. Inspection and the following exploratory comparison
were prompted by the discrepancy. No claim about vocal physiology
follows from it.

Use the representation environment and the 0236 catalog. Run notes.py
to refresh the local estimates, run.py for the table, inspect_notes.py
for the local panel of octave agreements and disagreements.

**What changed.** Stop treating an upward run as a general feature of
begging. Measure the intermediate spectral peaks explicitly and test
the direction of change with an estimator that covers adult calls.
