# 0182 · Can the model rank voices sharing a microphone?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Start with 13 exchanges on 12 dates from the named pair in 0159.
Require two marked notes per side and a gap over 60 ms. Use 215 solo
training files after excluding those dates. Compare the score from
each side of one recording, with an adaptive end based on a 12 dB
fall or a fixed 250 ms duration. Necklace opened five exchanges.

Both versions ranked all 13 correctly, including five with at most
two seconds between turns. Independent decisions named both birds
correctly in ten adaptive and nine fixed cases. Level alone ranked
ten correctly. Quiet controls for the same pair appear in 0180,
and 0183 checks the role mapping and shifts the analysis windows.

This subset was selected for legible turns, and a relative score can
succeed when both windows receive the same name. The reference order
comes from one observer.

**What changed.** Use this as a diagnostic for well-separated events. Check the entire 0140 series, including failures, before estimating practical performance.
