# Experiments

One question, one folder, one answer written down.

`phases/` is the plan — a programme decided in advance. This is the opposite:
the questions that come up mid-session and get answered with thirty lines of
numpy. Those answers kept evaporating. "Is my mic good enough", "is that a real
call type or the model guessing", "would a denoiser help" were each measured
properly and then lost, so the next time they came up the work started over.

## Where the findings are

Written 2026-12-18, when the folder count passed 490. Most folders are
measured nulls, which is as it should be, and nothing here should be deleted
for being one. These are the ones to read first.

**About American Crows, and checked by someone other than their author**

- **Accents.** 0326, 0331, 0344, 0345, 0346. Western crows call about 1.3
  semitones lower than eastern ones; four more places differ from what
  surrounds them; the Pacific Northwest coast has the roughest voice; the
  high Appalachian piece is not Fish Crows. Each was audited and the audits
  changed them. On the public site.
- **Caws slow down within a run.** 0141, 0145 and 0148 (the gaps grow by
  about 20 ms a step, the caws do not), 0162 (the next run starts fast
  again), 0171 and 0172 (other corvids lean the same way), 0257 and 0260
  (hand-marked calls of known birds). 0347 found it again with a detector
  that shares no code with them: 64% in each archive.
- **Guessing the region from the voice.** 0348 and 0349; 0349 audited and it
  stands. From seven measures of one recording's calls a model says
  West or East 69% of the time. From BirdNET's fingerprint of the same calls
  it is 84%, in states and for recordists it never met, and a stranger's
  calls mixed into a recording give away the stranger's side and not the
  recording's. The audit's better control: other loud sounds from the same
  recordings, no crow in them, give 60% where the crow calls give 82%. The
  84% is California at 92% and the interior West at 81%. So place is in the
  calls, and most of it is not in the pitch and roughness we measure. A recording's background alone is worth 62%,
  which is the thing to remember before training anything on whole clips.
  0621: the fingerprint also draws a better map. Drawn from two halves of
  the recordists, the pitch map agrees with itself 0.50 and the
  fingerprint's 0.90, and inside a side 0.39 against 0.61. Not audited. The
  Accents page shows the model's chance of West as a map layer. 0623: that
  one dial is not the whole of it. Six regions need three dials and the
  interior West is not a blend of California and the East. Audited, and
  both stand. The Northwest coast is off that line by its whole length from
  the Columbia north and by a third in Oregon, which was the audit's
  finding; the page has a layer for each of the three western voices.
  0622 is a count, not a finding: the corpus has enough Carrion Crows to set
  Germany against the UK and not enough to map either. 0624 found that
  calls through CrowGPT2's codec still tell West from East 82% of the
  time against 84% untouched. [0625](0625-region-token/) trained a separate
  generator with a region token. With the microphone fixed, 0349's judge
  voted West on 77% of scorable West requests and 17% of East requests
  in a fresh test. Only a third of requests yielded an isolated call.
  Backgrounds moved too. Utah shares Interior West. In the [0626 blind
  listening pool](0626-regional-caw-listening/), Ben preferred the
  regional caw for naturalness 14 times and CrowGPT2 once, with three
  ties. Recognising a region by ear remains untested. Experiments
  0624 through 0626 have not been audited.
- **What the archive cannot show.** 0320 to 0325 and 0327 to 0329: no
  reaction by listeners, no hush at a raptor, no change at an arrival, each
  with how large an effect the test could have seen. Audited.

**Tools that passed their own tests, and that nobody else has rerun**

- 0208 and 0209: two callers in a stereo recording, and the calls that
  collide.
- 0213 and 0248: a rattle finder that carries from American to Hooded
  Crows.
- 0137: bill tips in video stills.
- 0200, 0205 and 0210: the event detector produces the look of turn-taking
  on its own, by losing calls that overlap. Read these before believing any
  reply or exchange counted from one microphone.

**The blocks, so a number says roughly what it is**

- 0001 to 0131: the project's own history. The microphone, BirdNET, the
  codec, the generator, the field recordings.
- 0132 to 0278: one long session on rhythm, two named Hooded Crows,
  rattles, and begging on video. `POSITIVE-FINDINGS-0195.md` is its own
  summary of the first third. Eleven folders have no write-up.
- 0320 to 0331 and 0344 to 0347: tests of the archive, and the accents.
- 0340 to 0343 and 0350 to 0538: one sixteen-hour session on other
  studies' recordings of other animals, mostly rooks and zebra finches.
  Plans were committed before results and two headline results reran to the
  byte. Two folders are about American Crows (0444, 0445) and both missed.
  What carries over to crows is method: mates can be found from call timing
  when the caller of every call is already known (0340, 0397, 0410) and
  much less well when callers are guessed from the sound (0356, 0374); a
  model trained on artificial mixtures names overlapping callers better
  (0362, 0373); microphone delays, which calls are kept, and each bird's
  own rhythm each produce the look of an exchange (0364, 0527, 0368).

## Layout

```
experiments/
  0004-snr-vs-confidence/
    README.md      the question, the method, the numbers, what changed because of it
    run.py         re-runnable, no hardcoded home directories
```

Numbered so the order is legible, slugged so the list reads as a table of
contents.

## Names you will hit that no longer resolve

Experiments 0024 through 0045 cite **PLAN-TIMBRE** by name — its work packages
(WP1, WP2), its gates, its "diagnosis point 4", its branch structure. It was
`crowgpt/PLAN-TIMBRE.md`, a plan for chasing the robotic timbre out of the
generator, and it was **deleted on 2026-08-05** along with `EXPERIMENTS.md` and
`ASK-FOR-HELP.md` — the commit calls them "the fake plans", which is the right
verdict: they asserted a programme and a summary that the folders had already
overtaken.

The references are kept rather than scrubbed because each one attributes a
specific claim — a gate, a threshold, a premise — and the attribution is how you
tell an inherited assumption from a measured one. What the plan concluded
survives in the experiments that tested it: **0028** and **0039** on whether any
codec is transparent, **0030** and **0032** on the flat-versus-ladder branch,
**0035** on filling the fine stages. Where a folder says "PLAN-TIMBRE's gate",
read it as "the gate we set before measuring" — which is exactly the thing those
experiments went on to move.

## What belongs here

An experiment, not a script. The test is whether it answers a question someone
asked, and whether the answer would be worth reading in six months. A one-off
data fix is a script; "does confidence track SNR" is an experiment.

**Write the result down even when it is boring.** A measured null — no hawk in
either recording, denoising costs more than it recovers — is worth exactly as
much as a positive one, and it is the kind nobody remembers having done.

**Say what changed.** Every README ends with what the answer altered: a
threshold, a purchase, a decision not to build something. An experiment that
changed nothing should say that too.

## Running one

Most need BirdNET or scipy, which live in the representation venv:

```
pipelines/representation/.venv-birdnet/bin/python experiments/0004-*/run.py
```

Audio comes from the field server's media directory. Override with
`FIELD_MEDIA=/path/to/media`; the default is `fieldserver/instance/media`.
That corpus is gitignored, so a result here is the durable part — the numbers
are committed, the audio they came from is not.
