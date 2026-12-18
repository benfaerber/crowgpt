# 0471 · Yesterday's rule is audible in today's mistakes

**All 12 birds** waited disproportionately for yesterday's rewarded
type after the reward switched to a different category. This survives
restricting the test to example names the bird had never been given
in the logs. Given ten unrewarded categories, the errors in just
50 starts identified yesterday's category **27.3%** of the time.
Using the whole day's first presentations raised that to **62.3%**
in a follow-up comparison. Uniform guessing gives 10%.

[Plan](PLAN.md) · [all results](results.json) · [analysis](overnight.py).
Run `python run.py` here with NumPy after
[0469](../0469-decisions-on-the-last-day).

## Know the task

Each day a zebra finch could wait for food or interrupt the example
and move on. Only one of eleven call types paid. On a switch, a
bird could keep waiting for the old type, learn the new one, or do
both. We know today's task when choosing the ten candidate types.
We use the choices, without training a classifier or inspecting the
recording, to ask which type **used to pay**. An error can also be
simple inaction.

The published study already demonstrated classification of novel
voices given a previous rule in a separate, two-type experiment.
This is a test of how much of the history can be recovered from
**unrewarded decisions alone** in the eleven-type experiment.

## Planned test

Use the first 50 logged starts after each switch on consecutive
valid dates. Count accepted decisions on first logged filenames,
including rejected trials and other dates when checking novelty.
The type got food yesterday, the example name itself is new to
the listener. It may share parts or a source with earlier stimuli.

| Category today | Waits | Trials | Rate |
|---|---:|---:|---:|
| Yesterday's target, now unrewarded | 292 | 321 | 91.0% |
| Other nine unrewarded types | 1,771 | 2,836 | 62.4% |
| Today's target | 438 | 777 | 56.4% |

Within switch, subtract the rate for the other nine foils from the
old type's rate, then average switches per bird and birds equally.
Count a missing comparison as zero (9/112 switches). **+27.43
percentage points**, individual means +12.69 to +40.42.

Rank foils by their wait rate after adding two observations at the
day's overall foil mean for these trials. Split ties. Top score
27.27% (20 switches with sole correct winner). Pairwise rank
73.26%, counting ties as half. Shuffling yesterday's target between
switches with the same target today preserves the actual pair counts.
Across 99,999 draws, none equaled the observed difference or top
score. Including the observation once gives .00001 each. Null means
were +3.37 points and 11.32%. The schedules were fixed in the data.
The shuffle assumes exchangeability across switches with the same
current target, and the 112 switches share twelve birds.

## When does the pattern fade?

Pooled waits on first presentations, with listener-balanced top
scores. Early bins have few observations per category.

| Starts | Yesterday's type | Other foils | Today's type | Top score |
|---|---:|---:|---:|---:|
| 1–10 | 66/76 | 387/576 | 93/141 | 21.1% |
| 11–25 | 86/94 | 532/842 | 130/247 | 22.0% |
| 26–50 | 140/151 | 852/1,418 | 215/389 | 20.2% |
| 51–100 | 296/327 | 1,681/2,767 | 412/744 | 32.4% |
| 101–200 | 554/593 | 3,311/5,490 | 899/1,431 | 44.9% |
| After 200 | 2,989/3,555 | 16,298/31,189 | 3,583/4,921 | 58.0% |

After 200 starts the old type still drew more waits than the actual
target (84% vs 73%). Different bins cover different trials and sets
of birds. The higher top scores later can reflect more examples
per category. The full day's first presentations gave 68 sole
correct winners, plus fractional ties. With repeats included the
whole-day score was 59.7%.

## Checks and a new question

* All accepted trials in the first 50 gave +29.53 points. Keeping
  even rejected starts gave +24.40. The next distinct target on an
  uninterrupted run showed the **opposite** pattern, −12.07 points
  over 91 switches. A future target may have had no prior training.
* Before the first food in the first 50 starts, 75/89 vs 452/716.
  For source labels absent from yesterday's target trials,
  69/72 vs 1,148/1,874. Only 42 switches supported each comparison.
  Source availability varies across types, and absence yesterday
  does not imply the source has never been heard.
* Other types in yesterday's functional family also drew high wait
  rates early (235/293 vs 1,536/2,543). The foil sets differ, and
  related types may already be confusable with today's target.
  This comparison needs its own control for acoustic and task history.

## What changed

An error table for today's task contains a large signature of
yesterday's rule. We should test shared confusions in this experiment
after separating recent rewards from current category similarity.
This says nothing on its own about a bird's understanding of a call.
