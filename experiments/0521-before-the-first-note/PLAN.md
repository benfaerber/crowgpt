# 0521 · Before the first note

Is there advance evidence about **which** bird is about
to start after a pause? Compare the two tags at the same
time. Use only past signal. This is an offline prediction
given that an onset will happen, without knowing the bird.
An earlier look at the marks gave upper bounds of 128
and 186 starts for a half-second pause.

* Two seven-minute files of 0518. Use a confident named
  transmitter start with at least .50 s of silence since
  every previous annotated interval, including unsure and
  room marks. Treat starts less than 35 ms apart as part
  of this onset. Anchor at the earliest such start. Require
  ≥.6 s of recording history and exclude a second tagged
  bird starting within 35 ms, or a previous mark still
  active. Count each such start once.
* Use a fourth-order causal 12–23 Hz filter on both body
  channels, with no backward pass. For each, take RMS
  in [−200,−50) ms relative to [−450,−300) ms. The
  larger ratio nominates that sensor. Primary measure
  is balanced accuracy, giving each bird equal weight
  within a file. No calibration or threshold fitting.
  Compare to reassigning labels among starts within
  consecutive one-minute blocks. Require ≥.60 and an
  upper tail ≤.05 in each file. Treat this as descriptive
  given bout dependence, two pairs and nonrandom order.
* Report each bird, fixed earlier windows, a later
  endpoint, alternative bands, requiring a full second
  free of marks and the same measure from another
  source of movement evidence, frame-to-frame changes
  in power received on four antennas. For that control
  only use frames complete before each boundary.
  Check change on each side as well as the contrast.
  Radio frequency tracking can be disturbed by changes
  in reception or location, and fast variation can
  accompany movement unrelated to signaling. Even a
  hit would require independent confirmation.
