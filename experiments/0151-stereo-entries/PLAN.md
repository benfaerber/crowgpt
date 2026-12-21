# A larger check on timing

Use existing American Crow recordings and the 0138 recordist split. Extract
changes in stereo position independently of the timing comparison. Look for
two repeating sources with distinct left/right level or phase patterns.
A change of position may also be a moving bird or a different sound. A
second source need not be responding to the first.

Use half 0 and synthetic overlays of real audio for development. Verify on
solo recordings and known mixtures including overlap before interpretation.
If masking strongly suppresses early entries or produces many spurious
ones, report that and limit conclusions. Preserve half 1 for a check of
the final protocol. These recordings have been studied for other purposes.

For isolated starts followed by at least three pulses from A, locate B after
A's second onset. Report where B enters relative to A's last onset and
offset. Compare opening pace with B's delay from the end, holding pulse
count fixed. Look specifically for early entries before a future A pulse.
An association with elapsed duration alone says little. Inspect examples.

## Before opening half 1

Freeze the detector in spatial.py and run.py after 8 development cases.
Require a recurring coherent phase or level difference, two supporting
anchors per group, median cross leakage below −10 dB, pulses lasting
110–780 ms with 240–1120 ms onset spacing (max/min at most 1.7), peak
level range at most 12 dB, purity at least −3.5 dB and crow detection
at each peak. Require B to start after A's second pulse and within two
seconds of A ending, with at least two B pulses. Use the 60 ms margins
of 0150 and same-count pairs across recordists.

Known overlays with the original stereo balance recovered only 62/299
at −600 ms vs 106/299 at +350 ms. Treat the scan as case finding only,
even if some aggregate timings look promising. No prevalence estimate.
Check every held-out early case visually. Do not change the detector
based on these results.
