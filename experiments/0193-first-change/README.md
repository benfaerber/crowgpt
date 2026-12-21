# 0193 · Can a threshold flag a reply?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Fit a threshold at the 90th percentile of the largest adjacent
spectral change in each of 104 training solos. Exclude the union of
0150 and additional solo dates. Test the first exceedance on 56
marked exchanges and 116 extra solo clips. Use the same comparison
for changes in level.

The filtered spectrum rule fired in 46 exchanges, landed within
150 ms in 31, and fired on 39 solos. Only 103 solos and 53 exchanges
had enough peaks. An unscorable file has no alarm. The level rule
gave 45 alarms, 30 hits and 38 false alarms. AUC was 0.725 for
spectrum and 0.735 for level. Raising the spectrum threshold to
the 95th percentile still gave 32 false alarms.

Training solos were used for both fitting the call filter and
calibration. The descriptions of the evaluation solos also differ.
The nominal training false-positive rate failed to transfer.

**What changed.** Do not use this threshold to declare that another bird has arrived.
