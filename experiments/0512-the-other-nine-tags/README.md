# 0512 · The other nine recordings

**The microphone-only test fell short.** The brief
12–23 Hz increase around probable adult crow calls was
smaller than in the paired hour and reversed in one of
four other recordings. Eight of 126 allocations of the
four adult labels tied or exceeded the observed difference.
A louder subset looks much better. The difference weakens
in comparisons matched on sound level and timing.

[Plan](PLAN.md) · [Full comparisons](results.json) ·
[The paired hour](../0511-sound-and-vibration/README.md)

### Fixed test

All tags are on adult crows. The ten one-hour files each
mark one of two kinds of call. Notes on the corpus assign
adult crow and cuckoo chick by event spectra and number
of files. These labels are **inferred**. Other species
can be audible during the marks. Only file 8 has synchronized
accelerometry in this set and it was used for development.
Files 1 and 2 share one wearer, 3 and 4 another. Files
1–4 are from one site.

Take log sound RMS in 12–23 Hz as in 0511. Compare
−40 to +100 ms with the mean of flanks −240 to −100
and +160 to +300 ms, using the left edges of 20 ms
bins. Average the log contrasts per file. Ratio below
is the exponentiated mean. A value of 1 means no rise.
Rank compares a mark with 80 alternatives at ±4 s in
100 ms steps. For the upper tails, jointly shift all
calls within each bout, drawing independently by bout
and including the observation. Same grouping as 0509.
No positive mark was lost to edge cuts.

| File | Probable target | Calls | Bouts | Ratio | Mean mark rank | Tail / 100,000 |
|---|---|---:|---:|---:|---:|---:|
| 8 | adult, development | 100 | 10 | 1.533 | 68% | 1 |
| 5 | adult | 195 | 23 | 1.081 | 52% | 8,811 |
| 6 | adult | 22 | 7 | 1.300 | 62% | 1,610 |
| 7 | adult | 28 | 7 | .956 | 49% | 62,941 |
| 9 | adult | 120 | 8 | 1.172 | 56% | 1,816 |
| 1 | chick | 184 | 1 | .982 | 49% | 68,985 |
| 2 | chick | 229 | 14 | .997 | 50% | 52,109 |
| 3 | chick | 54 | 5 | 1.047 | 52% | 30,306 |
| 4 | chick | 823 | 14 | .979 | 48% | 83,689 |
| 10 | chick | 445 | 9 | 1.012 | 51% | 32,599 |

### The transfer problem

Mean log contrast across the four new adult files .114,
chick files .003. Grouping the chick files by bird gives
.004 and by site .006. The file comparison uses an
exchangeability assumption undermined by site, behavior,
shared recorders and target selection. Individual marks
are also dependent. Shifts assume local stationarity.

* Equal weighting of bouts within files gave a difference
  of .182 (7/126). First events alone gave .216 (9/126).
  Dropping any call with clipping around onset or during
  the event gave .100 (12/126). Trimming 10% at each end
  within files gave .112 (11/126). Requiring .24 s clear
  of other marks on both sides left adult scores .079,
  .262, −.191 and .125. Slower sequences give a similar
  exception in file 7.
* In the louder half of each file, adult scores exceeded
  chick scores in all 20 file pairs, mean .217 versus
  .004. In quieter halves it was 10/20, .010 versus .002.
  Several neighboring bands also gave complete separation
  (50–100, 100–200 and 200–400 Hz). These are exploratory
  slices with many comparisons and potential vocal energy.
* Match without replacement across targets within .1 s
  duration, 6 dB at 700–3,200 Hz and .2 s on preceding
  and following gaps (cap each gap at .6 s). Maximize
  the number of pairs then minimize squared differences
  scaled to the limits. Adults were higher in **95/193**
  pairs, mean difference .037. Halving all limits gave
  50/90, difference .112. File 5 contributes 136/193
  and 67/90. Level distributions overlap incompletely.

Run `python run.py` after 0511, same packages. The per-file
quantiles, event filters, band scores and assignment
balance are in the saved results.

**What changed.** Keep the motion result specific to the
paired bird. The acoustic cue alone cannot reliably
separate these marks across recordings or assign an
individual caller. Look for simultaneous recordings or
independent speaker labels.
