# 0349 · Does BirdNET's fingerprint of a call place a crow better than seven measures?

**Yes, by a wide margin, and the gain is in the calls.** From BirdNET's
description of up to three of a recording's clearest calls, a model says West
or East correctly 84% of the time on recordists it never saw (95% interval
83% to 86%). 0348's seven measures gave 69% on the same recordings. The 84%
is two Wests averaged: California's recordists are called right 94% of the
time and the interior West's 73%. Other loud sounds cut from the same
recordings, which are no crow, give 60% where the crow calls beside them
give 82%. With everything the seven measures can predict taken out, the
fingerprint still guesses 81%. So there is more to where a crow is from than
pitch and roughness as we measure them. What the more is, this does not say.

[Plan](PLAN.md) · [Results](results.json) · [After the plan](exploratory.json)

Ben asked whether there is more to an accent than roughness and pitch, and
whether a BirdNET fingerprint would give better regions.

[Audited](AUDIT.md) by a separate agent with its own folds, models and
scoring: the headline stands and every figure here reproduced. It changed
three things, each marked "audit" below. The twins' background check could
hardly have failed, and a control of its own does that job better. The West
is two things. And the guess steps at the plains.

## What was guessed, and how well

Nothing new was measured. 0326 stored BirdNET's 1,024 numbers for each
recording's three clearest calls, each cut out and centred in silence (up to
three: a quarter of recordings have one or two, and score 79% and 81%). They
are cut to their 64 strongest directions inside the training folds and given
to 0348's logistic regression, on 0348's recordings, folds and scoring: 8,759
recordings, 3,061 recordists, a recordist's recordings all in one fold.

From one recording:

| Guess | Chance | Seven measures | Fingerprint | Gain |
|---|---:|---:|---:|---:|
| West or East | 50% | 69.2% | **84.2%** (82.7–85.5) | 15.0 (13.0–17.0) |
| West, East or the Northwest coast | 33% | 56.3% | 76.2% (74.3–78.0) | 19.9 (17.6–22.3) |
| Which of 0344's six pieces | 17% | 31.6% | 51.3% (49.6–53.1) | 19.8 (17.7–21.8) |

From everything one recordist uploaded: 87.4%, 79.5% and 54.5%. A western
recordist picked at random scores more western than an eastern one 94% of the
time (93 to 95); the measures gave 76%.

The six pieces were drawn in 0344 from the pitch of these same recordings, so
that row is not a clean test for either column. West, East and the Northwest
coast are lines on a map.

256 directions instead of 64 gives 85.6%, 75.4% and 50.1%. Fingerprint and
measures together give 84.5%: the measures add nothing the fingerprint lacks.

All of the plan's bars are met. My guesses beforehand were 72 to 78% from one
recording, which was six points low, and a small leak from the background (52
to 55%), which was not seen. The intervals reach 53.2% and 53.6%, so a leak
of two or three points is not ruled out.

## Is it the crow or the recording?

BirdNET names bird species for a living, and a recording's background is full
of birds that live in one half of the continent. The same model on BirdNET's
view of each recording's **quiet gaps**, with no crow in them, guesses West or
East 61.8% of the time (59.9–63.5). That is the worry.

Each recording has a twin: a stranger's calls, from more than 500 km away,
mixed into this recording's own background and cut out the same way. 7,179
twins have a side for both parties. Each is scored for the voice by the model
that never saw the stranger, and for the background by the model that never
saw the recording it was put in.

| The stranger's side, background held fixed | Seven measures | Fingerprint |
|---|---:|---:|
| Twins in western backgrounds (170 western strangers, 1,113 eastern) | 71.9% | 90.6% (87.8–93.4) |
| Twins in eastern backgrounds (1,233 and 4,663) | 76.8% | 92.9% (91.5–94.3) |
| Average | 74.4% (71.5–77.3) | **91.8%** (90.0–93.4) |

The fingerprint's gain on strangers is 17.4 points (14.5 to 20.3), the same
size as on real recordings.

| The background's side, stranger held fixed | Seven measures | Fingerprint |
|---|---:|---:|
| Western strangers | 50.3% (45.0–55.5) | 47.9% (42.5–53.2) |
| Eastern strangers | 52.4% (49.7–55.3) | 51.0% (48.2–53.6) |

Chance in every cell. On the 1,443 twins whose recording and stranger were
both unseen by the model, the voice is 92.3% (88.8–95.0) and the background
49.4%.

**Audit: this could hardly have come out otherwise.** The quiet background
swapped under a twin barely reaches its fingerprint. A model taught on
purpose to find the host's side in a twin gets 52%, where the host's own
quiet gaps give 70%. So the 49% says the quiet background is not in the
fingerprint to be read. It does not say the model ignores the recording.
`twincheck.py` plants its hiss at full strength, which real twins do not do.

**Audit: other loud sounds from the same recordings.** The control the twins
cannot give. Up to three other loud sounds were cut from each excerpt the
same way and described by BirdNET: same recorder, same place, same twenty
seconds.

| The West or East model shown | Recordings | West or East | The same recordings' calls |
|---|---:|---:|---:|
| Other sounds BirdNET calls a crow | 4,681 | 83.0% | 83.4% |
| Sounds with every crow species under 0.02 | 1,255 | 60.0% (56.1–63.8) | 82.2% |
| Two models taught on those 1,255 alone | 1,255 | 58.2% | 80.2% |

Something of the recording gets through, six to ten points above chance,
about what the quiet gaps show. The rest is in crow sounds.

Other checks from the plan:

| Check | West or East from one recording |
|---|---:|
| Labels dealt among recordists at random | 49.0% (47.1–51.0) |
| Learned on people only in archive A, scored on people only in B | 84.7% (82.3–87.2) |
| Learned on B, scored on A | 83.8% (82.0–85.6) |
| Xeno-canto recordists in neither archive (12 western, 34 eastern) | 86.7% (73.8–96.9) |

On the Xeno-canto people the measures gave 81.4%. Twelve western recordists
cannot rank the two: the gain is 5 points, anywhere from 13 down to 23 up.

## More than the seven measures?

The fingerprint's 64 directions, less a straight-line fit to each from the
seven measures (fitted in the training folds), still guess West or East 80.7%
of the time (79.1–82.2), three and a half points under the whole fingerprint
and twelve over the measures themselves. The same leftover hears a stranger's side in
88.0% of twins (85.7–90.1) and the background in 49.4%.

That passes the plan's test, and it needs reading with care. `twincheck.py`
plants a western pitch and nothing else, gives the measures a noisy meter, and
the leftover still ranks a western recordist above an eastern one 76% of the
time: what a poor meter loses stays in the fingerprint. Ours is known to misread low and rough voices. So this shows
that the fingerprint holds far more about place than our seven numbers do. It
does not show that the extra is something other than pitch and roughness
heard better.

## What a twin cannot rule out, and three looks at it

A twin carries the stranger's calls as they were recorded: the echo of the
place, the microphone, and anything else sounding while the crow called. "In
the calls" means inside the call's own stretch of sound. None of the
following was planned.

**Places never seen.** Each state or province guessed by a model that saw no
recording made there and no recordist who ever recorded there, 60 held out
one at a time (the 387 recordings with no state named count as one): 83.5% (81.9–84.9) for the fingerprint, 67.4% for the measures.
It is not recognising the neighbours.

**The same recordist on both sides.** 85 people have recordings in the West
and in the East. A model that never saw them scores their western recordings
more western than their eastern ones for 96% of them (92 to 100); the
measures manage 79%. Same person, and by the audit the same account for 83
of them; the 70 who used one file format within two years give 97%.

**Only the surest crows.** The half of recordings whose calls BirdNET is
surest are American Crow (score 0.81 and up), trained and scored alone: 86.0%
against 72.6%. West and East have the same typical score (0.79 and 0.81), so
it is not western recordings sounding less like crows.

**The recording taken out.** The fingerprint less what the recording's
conditions and its quiet gaps predict of it: 82.4%. The model trained on
calls, shown only the quiet gaps: 54.9%.

## State by state

Share of each state's recordists called western, when the state was left out
of training. States with 20 or more recordists.

| On the western side | Recordists | Seven measures | Fingerprint |
|---|---:|---:|---:|
| California | 292 | 69% | 95% |
| British Columbia (the part filed with the West) | 22 | 68% | 91% |
| Arizona | 23 | 74% | 83% |
| New Mexico | 40 | 75% | 82% |
| Utah | 22 | 68% | 77% |
| Alberta | 54 | 59% | 65% |
| Colorado | 84 | 73% | 64% |

| On the eastern side | Recordists | Seven measures | Fingerprint |
|---|---:|---:|---:|
| Québec | 95 | 43% | 30% |
| Wisconsin | 52 | 39% | 21% |
| Illinois | 47 | 34% | 19% |
| Ontario | 185 | 33% | 15% |
| New York | 135 | 26% | 13% |
| Massachusetts | 102 | 36% | 12% |
| Nova Scotia | 36 | 56% | 11% |
| Florida | 210 | 31% | 11% |
| Maine | 39 | 46% | 10% |
| Virginia | 97 | 17% | 10% |
| Texas | 161 | 32% | 7% |
| Vermont | 56 | 39% | 7% |

The other seventeen eastern states are in `exploratory.json`; none is called
western more than 20% of the time.

The far Northeast, which the measures took for the West about half the time,
is placed. The fingerprint is least sure along the east side of the Rockies:
Colorado and Alberta are called western two times in three, California
nineteen in twenty.

**Audit: two steps, and nothing drifts in the East.** By longitude, the
share of recordists called western is 92 to 95% from the Pacific to 114°W,
71 to 77% from there to 104°W, and 2 to 16% in every band east of 100°W,
flat to the Atlantic. Only 13 recordists sit between 104 and 100°W. A model
taught only on California and the Northeast, which never saw the line, puts
the interior West halfway (a chance of West of 0.40 to 0.46) and everything
east of the plains at 0.07 to 0.16. California against the East is 91.8%,
the interior West against the East 80.6%.

## What this does and does not show

It shows that where a crow was recorded can be read from BirdNET's
description of its calls far better than from our seven measures, that the
recording's quiet background is not what is being read and its other loud
sounds carry little (60% against 82%), and that it holds in states and for
recordists the model never met.

It does not show what is being read. The candidates are a voice quality we
do not measure, pitch and roughness heard better than our meter hears them,
how many birds call at once, and how sound carries in the country the crow
lives in. The last is not the crow, and the other-sounds control narrows it
without closing it: a caw carries further than a nearer, fainter sound and
may bring more echo with it. The audit made two candidates unlikely. A
different mix of ages: winter alone, with no young calling, gives 86.5%. A
different mix of call types, as far as the shipped call-type model can tell:
30% of western and 27% of eastern recordings are typed mostly plain, and
they score 81% against 86% for the rest. A fingerprint cannot be read off,
and the plan set that question aside.

It does not show anything about one bird. A recordist is not a crow.

## What changed

- **0348's "no region guesser for the site" is reopened.** 84% from one
  recording clears the 75% set beforehand and survived a separate audit.
  Building one is Ben's call. It would say California with more confidence
  than the interior West.
- **Use the fingerprint, not the seven measures, wherever an analysis needs
  to know or control for region.** It is 15 to 20 points better at every
  grain and already holds what the measures know.
- **The accent on the site is a small part of what differs.** Pitch and
  roughness are true and are the part we can name. Nothing on the site
  changes yet.
- **Two experiments follow from this.** What the fingerprint hears: filter or
  cut the calls, describe them again, and see which change moves the guess.
  And whether a map drawn from the fingerprint is better than the pitch map,
  which 0621 answered: it is.
- **The audit's other-sounds control is the one to reuse.** For any claim
  that a model reads the crow and not the recording, cut other loud sounds
  from the same excerpt and show the model those. The twins swap only the
  quiet background and cannot say this.

## Running it

With `crowgpt/.venv`, at low priority and eight threads: `twincheck.py` (made-up
recordings, eight checks), `run.py`, then `doubts.py`. About a minute each.
