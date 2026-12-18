# 0486 · A whistle in the gaps

**The two short, falling whistles in passage A arrive at the
microphones in the opposite order to the five marked rook
calls.** The difference between these two sets of arrival
delays is about 8.7 ms. An additional acoustic stream is a
reasonable explanation. Its source is unidentified. Neither
the notes nor these measurements establish a third rook.

[Listen to the passage](../../data/experiments/0379-what-calls-reveal/index.html#between)
· [Plan and prior inspection](PLAN.md) · [Results](results.json)
· [Code](falling.py). Run `python run.py` with the original stereo
file and annotation readers from [0468](../0468-the-intervening-voice).
Uses NumPy, SciPy and SoundFile. Both example windows were chosen
while inspecting the recording.

## Which microphone heard it first?

Estimate lag in samples at 48 kHz, microphone one minus microphone
two. A negative sign means mic one led. Use a Hann window and the
largest positive cross-correlation in ±20 ms, retaining phase and
weighting by the square root of the cross-spectrum magnitude from
2.3–4.7 kHz. For the last column throw phase away and correlate
the time courses of spectral magnitudes at each frequency, pooling
over the band at 24-sample resolution.

| Time from first female start, s | Mark | Main | Phase only | Raw | Magnitude timing |
|---|---|---:|---:|---:|---:|
| 0–0.430 | Female | −288 | −289 | −288 | −288 |
| 0.535–0.730 | Whistle | +129 | +129 | +129 | +144 |
| 0.921–1.114 | Male | −283 | −283 | −283 | −264 |
| 1.360–1.776 | Female | −288 | −288 | −288 | −288 |
| 1.954–2.167 | Whistle | +130 | +146 | +130 | +72 |
| 2.275–2.486 | Male | −286 | −286 | −285 | −288 |
| 2.625–3.349 | Female | −292 | −292 | −291 | −288 |

The main peaks for the two whistles are .592 and .468 in units
where equal phase at all retained frequencies gives 1. Within
24 samples of −289 the strongest peaks are .116 and .050.
The sign is consistent on both band halves and on odd and even
100 Hz bands for all seven windows. The finer delay for the
second whistle is less certain. The envelope estimate ranges
well away from the main peak.

## Is the location distinctive?

On mic two alone the descent search places windows at 622 and
2,080 ms, also at 1,135, 1,324 and 1,708 ms in this passage.
Look elsewhere in the same hour, omitting ±10 s around the
first start. Keep 160 ms windows centered on steep falling
traces, without using the cross-channel timing. Test equal
lengths of sound in which mic one is shifted by half a second.
The two lag ranges are within 24 samples of the indicated
centers. The strong-peak diagnostic uses a threshold of .30.

| Other windows | Total | Near +129 | Shifted | Near −289 | Shifted |
|---|---:|---:|---:|---:|---:|
| All descents | 4,787 | 458 | 122 | 117 | 120 |
| No overlap with a mark | 4,476 | 406 | 115 | 110 | 108 |
| Same, peaks ≥.30 | 3,584 original / 108 shifted | 337 | 3 | 91 | 0 |
| Named non-song calls, full extent | 356 | 74 | 10 | 5 | 12 |

A matching delay occurs on descents in 52 distinct minute bins.
It also occurs on many marked calls by several different birds.
Follow-up count from the local index shows that **56 of the 74**
matching marks are by the female in this passage, at other times.
For this one stereo pair a matching delay alone is weak evidence
of identity. The trace detector sees a wide range of sounds,
including parts of known calls, with no species or source filter.
The repeated time windows are dependent. The shifted control
breaks common sound between the two microphones.

## What changed

The apparent pauses contain acoustic events with a very different
stereo signature from the two marked voices. Preserve both
channels when testing the number of speakers or interpreting
a gap. The microphones are uncalibrated. Echoes and other sounds
inside or outside the aviary can influence the peak. This finding
does not identify an omitted participant or a response.
