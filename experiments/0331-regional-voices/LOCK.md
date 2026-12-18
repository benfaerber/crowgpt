# 0331 · What was fixed before Xeno-canto was scored

Written 2026-12-17 after `run.py` finished and before `outside.py` was run.

- **Groups accepted by the planned rule: 2.** Two groups beat one by 0.0132
  (0.0055 to 0.0220). Three did not beat two (0.0043, −0.0008 to 0.0099).
- **The map is `map.json` as committed with this file.** Group 0 is the
  larger one (2,412 people), group 1 the smaller (797 people).
- The planned outside test does not use the map: West minus East in pitch by
  0326's hand-drawn line.
- `outside.py` was first run on the main archives' own recordings to check the
  code, and gave −1.29 semitones there (0326's audit: −1.28). No Xeno-canto
  value had been looked at by region when this was written.

Still to come, and exploratory: one other way of cutting the map (smoothing
it first), decided on after seeing that the planned cut did worse than the
hand-drawn regions. It was not run before this file was committed.
