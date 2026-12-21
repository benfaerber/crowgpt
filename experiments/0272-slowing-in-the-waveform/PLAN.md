# Does the observed slowing survive a different clock?

0260 grouped calls by recording block. After linking audio we know
which original and recording contributor each excerpt probably came
from. Several blocks can come from one contributor. Recheck the
estimate with those dependencies and new measurements of timing.
The calls here were included in 0260. This is an audit of a known
result and has no standing as an independent replication.

Use the strict 0270 set and the same gap limits and minimum length
as 0260. Average the last onset interval minus the first, in ms,
first per original recording and then per recordist. For each call
use the median energy time in the middle of the sound as an alternative
to the onset. Also locate rising and falling edges in the original
recording with a threshold relative to the loud part of the call.
Estimate both the time between starts and the gap after a call ends.
Report initial and final call lengths and the first and last gaps.
Give contributor bootstrap intervals and deletion ranges.

Refine edges from the 400–5000 Hz envelope. Smooth over 35 ms. Find
the peak in the given span. Search to either side for the connected
strong region down to 12 dB below that peak, allowing holes of 30 ms.
Restrict to halfway into neighboring gaps or 150 ms past a labeled
endpoint, whichever is nearer. Require 100 ms of duration. Also check
8 and 16 dB, alternative centers, short versus long sequences, the
extended set, and the effect of requiring quiet before the first
and after the last sound. Count exclusions. Keep model-based timing
claims separate from differences between already completed calls.
