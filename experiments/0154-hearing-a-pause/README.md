# 0154 · Can the first part of a caw forecast quiet?

**Loudness over time helped slightly.** We could not isolate a
dependable change in the current caw's tone. An exploratory association
with steadier loudness patterns was sensitive to pulse selection.

[Plan](PLAN.md) · [Forecasts](results.json) · [Envelope checks](audit.json) · [Variation](novelty.json) · [Reproduction](../0153-sound-before-silence/README.md)

## Decision before the next pulse

Use 0143's past-only detector and all its American Crow candidates. Predict
no new detected onset within 1.3 seconds of this onset. Use the decoded
16 kHz waveform from +20 to +140 ms for each of the three latest pulses.
The decision uses the level trace through +90 ms, with raw support through
+142 ms. The detector imposes at least 260 ms between pulses. These times
refer to offline audio. A file must have sufficient future observation time.
Files are tagged for species. Individual pulses can include other sounds.

The acoustic extractor checked the first eligible decision in each of
7,965 files by truncating the waveform at +140 ms, including the video
and supplementary samples. This supplements 0143's detector prefix tests.
Use the same training and evaluation methods as 0153. Fit on 36,916
pulses. Test on 46,483 from 1,154 other recordists.

| Features | AUC | Log loss in bits |
|---|---:|---:|
| Timing, ordinal, level and rise | .638 | .890 |
| Add the loudness profile | .648 | .882 |
| Also use spectra of the prior two pulses | .658 | .877 |
| Include the latest spectrum and changes | .658 | .880 |

The loudness profile gained .0073 bits (.0031–.0115). Spectral information
added .0027 (−.0041 to .0092) over the envelope model. Against the version
already given earlier spectra the gain was −.0027 (−.0076 to .0021).
Spectral gains over envelope were negative on recovered American Crow
audio and mixed video, with intervals crossing zero. Keeping predictions
fixed and using a more sensitive detector for future pulses gave +.0078
(.0014–.0140). This depended on the chosen target.

## Follow-up on the volume pattern

With a common penalty C=.03 the envelope gain was .0064 bits. Absolute
changes from the prior two pulses provided .0050, signed changes and
levels together .0006. In 35,847 cases with a strong crow detection near
all three pulses the full envelope gained .0068. When we compared calls
at the same position in the same recording, the paired improvement in
ranking was 1.6 percentage points (−0.7 to +3.9). A quieter peak ranked
the upcoming pause correctly 54.7% of the time after matching the two
most recent intervals within 50 ms. That fell to 51.0% in 0153's isolated
runs. The peak cue was picked from 28 single features on development data.

**Are the three pulses similar?** For each pulse, measure the absolute
difference between its relative loudness profile and the average of
the other two. Standardize six features on training data and average
them. The features describe mean, early and late levels relative to peak,
time near peak, peak placement and level variation.

| Latest deviation, low to high | Lowest quarter | Second | Third | Highest quarter |
|---|---:|---:|---:|---:|
| Test pause rate | 39.5% | 34.9% | 33.4% | 29.4% |
| Strong crow windows | 34.7% | 32.8% | 29.3% | 26.6% |
| Isolated runs, different endpoint | 49.4% | 46.3% | 46.5% | 46.3% |

Use training cutoffs and fixed inverse recordist frequency within each
sample. These are marginal associations. Earlier pulses could be unusual
too. In 3,711 same-file pairs matched for position and the latest two
intervals, scoring the latest deviation **relative to the other two**
ranked quiet at 49.8% (46.1–53.5%). Adding the latest deviation to timing
and overall variability gained .0007 bits (−.0001 to .0015). The isolated
comparison changes onset alignment and the target as well as selection.
Activity from several birds or noise can create varied pulses and more
future detections. The follow-ups reuse data and have no multiplicity
adjustment.

**What changed.** Keep envelope variation as a weak predictor for this
detector. Test the role of overlapping activity before attributing the
pattern to a bird deliberately marking its final caw.
