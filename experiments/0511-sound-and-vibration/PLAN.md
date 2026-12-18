# 0511 · Is the fast motion also in the microphone?

At 50 samples/s the 12–23 Hz component of **movement**
shows a brief rise at marked onsets. It does not track
call duration. The 20–200 Hz sound envelope matched
overall activity but also tracked call duration. Can
we use the microphone to detect this component without
using the call itself?

Use the single matched hour for development. Mask ±5 s
around all marks when calibrating agreement away from
calls. Use the first half to estimate a linear map from
phase-preserving microphone samples (decimated to 50 Hz,
bandpass 12–23 Hz with DC removed) to the signed fast
motion of all three axes. Allow 5 samples on each side.
Test on second half, apart from the edges. Compare the
reverse, one minute displacement and each axis. Look for
pooled correlation ≥.35 outside calls in each direction.
Check alignment by plotting the correlation by lag. A
close common waveform would suggest physical or electronic
coupling. A weak match leaves the mechanism unresolved.

Also test log envelopes with the same timing, 20 ms and
100 ms. Compare 1–10, 12–23, 25–50, 50–100, 100–200,
200–400, 400–700 and 700–3,200 Hz sound (steeper filters
than 0508), the 0508 low band and the raw axes. Separate
flight and other times. At call marks check the 0509
magnitude rank and the 0510 duration test, especially if
performance improves with frequency. Inspect marked versus
surrounding times and clipping. Test the **acceleration**
onset with simple first and second differences and against
a purely causal high-pass to assess ringing.

Use these measurements to select one possible acoustic
approximation for other microphones. Any transfer test
will need its own plan and appropriate controls. Neither
synchronized activity nor a shared waveform would identify
the caller.
