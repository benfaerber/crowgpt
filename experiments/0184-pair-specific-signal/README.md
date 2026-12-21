# 0184 · Is there information beyond the general sex score?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

On the same 116 additional solos and identical exclusions of 77 dates,
training on the 148 pair recordings gave 81.9% balanced accuracy versus
73.2% from 168 other-bird recordings. AUC was 0.916 versus 0.816.
The first model saved 0.218 bits per clip (date-weighted 95% range
0.111–0.320). In 15 matched dates its ranking was 90% versus 80%.

For a separate test, generate out-of-fold pair scores on training
dates with five date groups. Combine them with the other-bird score,
device, location, month and year. Adding the pair score improved log
loss by 0.217 bits (0.133–0.302) on the same test clips. This can
include pair-specific recording conditions or call habits.

Compare each test clip's loudest 300 ms after resampling to 4 kHz
and first differencing against sliding windows of the training and
remaining test recordings. Maximum absolute normalized correlation
was 0.505 across sets and 0.668 within test. None reached the 0.8
screen. Partial overlaps elsewhere could escape this check. The
plan referred to 16 kHz source audio, the search uses downsampling.

**What changed.** The pair score contributes beyond the estimated sex score. Test same-sex comparisons before treating it as individual recognition.
