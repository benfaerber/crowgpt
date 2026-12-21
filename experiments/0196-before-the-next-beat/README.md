# 0196 · Did the partner enter before another call was due?

**Six clear cases qualified. Only one showed another marked call by the opener.**
In exchange 12 the first bird's last interval was 710 ms, the other bird
entered at 520 ms, and the original bird called again at 760 ms. The
other five lack a later A mark. A call buried under B could look the same.

Use the 56 marked recordings from [0150](../0150-when-does-the-partner-enter/README.md).
At B's first onset, forecast the next A start by repeating the last gap
between A starts. Require a 300–1,100 ms interval and 100 ms of margin
on both sides of B. All ten resulting files have at least 1.2 seconds
of follow-up after the last A. Including weaker marks, three continued
and two were within 100 ms of forecast. With 150 ms margins, one of
five clear cases continued. Using mean pace gives one of six.

Four clear cases have an unambiguous opener, three Half Dome and one
Necklace. Compare the same bird on other dates at the same position,
within 100 ms of the initial pace, given no next A by the same elapsed
time. A solo recording must extend to comparison. When its end falls
before the 1.2 s horizon and no next A is observed, allow either outcome.
Average within each date, then across dates, then over the four cases.
The continuation bounds in solos are 54–72%, or 63–84% with the
same location and device. These are censoring bounds, not confidence
intervals. The single continuation among four is too little for a
reliable contrast. The observer descriptions used to select exchanges
may themselves give away when the first run ended.

From the project root, run `pipelines/representation/.venv-birdnet/bin/python
experiments/0196-before-the-next-beat/run.py` using the 0139, 0150 and
0180 caches. [Results](results.json) use 10 ms ticks unless labeled.
The local check sheet shows the preceding and following sound. Visual
inspection supports 12 and leaves possible masking in 14, 30, 55 and 61.

**What changed.** Treat missing marks under the partner as uncertain.
Test the comparison on a larger stereo archive and on blinded examples
where the opener's actual next call is known.
