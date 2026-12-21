# 0161 · Do consecutive trains repeat the number of calls?

Adjacent runs repeated the same count about as often as expected
given each file's mix of counts. A previous count still helped forecast
a new recording's other runs.

[Plan](PLAN.md) · [Order](results.json) · [Forecast](forecast.json) · [Reproduction](../0172-rhythm-direction/README.md)

Use the [0160](../0160-rhythm-across-pauses/README.md) within-file
random order test with at least three trains of two or more events.
In 664 test files from 283 recordists, 30.0% of neighboring counts
matched compared with 29.5% expected. The difference was 0.5 percentage
points (95% interval −1.1 to +2.0, order p=.54). With 3+ notes per
train the difference was −0.1 points. Development gave +1.0 points
(−0.7 to +2.6) on the original test.

Separately include files with two runs. Fit logistic regressions on
2,447 development transitions to classify counts 2, 3, 4, 5 and 6+.
Use the previous count bin as indicators, current first interval in
200 ms units, or both, with C=1. Give equal weight to recordists, files
within recordist and transitions within file. Test on 3,309 transitions
in 1,094 files by 421 other recordists.

| Information | Accuracy | Log loss, bits |
|---|---:|---:|
| Training frequencies | 32.8% | 2.240 |
| Previous count | 37.7% | 2.128 |
| New opening pace | 37.7% | 2.145 |
| Both | 39.8% | 2.059 |

Previous count added .086 bits (.040–.133) to pace with fixed forecasts.
There may be recurrent callers or situations in a recording. The order
test provides little evidence of immediate imitation. Selection uses
future events and the count bins include a pooled tail.

**What changed.** Include count history as context when forecasting.
Do not treat its gain as evidence for a count-by-count exchange.
