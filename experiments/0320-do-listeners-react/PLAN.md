# 0320 plan: do the other crows in view react when a crow calls?

Written 2026-12-16, before any movement at a call was measured. What had been
computed by then is listed at the end.

## Question

A crow breaks at least three quiet seconds with a call. Two or more crows are
in view. Do the ones that did not call move more, or less, in the next second
or two than they would have anyway? And does it depend on the call?

## Data

Every indexed clip (0129) that ever holds two tracked birds and is not mostly
music: 3,138 clips, first five minutes each. `sounds.py` hears them again, so
this is wider than 0126's 1,480 clips, and looks for quiet in the whole clip
and not only inside BirdNET's crow windows.

- **Call:** a sound of 0.06 to 0.8 s at least 8 dB above everything in the crow
  band for three seconds before it, in a window BirdNET hears as a corvid
  (0.25), and still heard as a corvid (0.1) when cut out alone and centred in
  silence.
- **Birds:** tracked since 1.6 s before the moment, at least 4% of the frame,
  read as a corvid from their crops, in boxes that do not overlap. A bird need
  not stay tracked afterwards.
- **Quiet moment:** a random time in the same clips with no sound as loud as
  the calls, and no corvid heard, from 3 s before to 1.7 s after.

## Measurement

Frames at 25 a second from 2 s before to 3 s after. The background is pinned by
following points outside every box. Each bird gets a fixed rectangle where it
stood at the moment itself. Its movement is the mean grey-level change over
0.12 s inside that rectangle. Its **response** is the log of movement after the
moment over movement from 1.5 to 0.3 s before it. A **phantom**, a bird-sized
piece of background of similar texture, is measured beside every bird.

Dropped: background not held; camera travelling more than 0.6 frame widths in
the five seconds; birds whose rectangle leaves the frame; second copies of a
sound posted twice (confirmed wave against wave).

## Taking the caller out

At most one bird in view is the caller, and we cannot say which (0132-0137).
Comparing the *second* most responsive bird at calls with the second most
responsive at quiet moments, the first idea for this experiment, is wrong: if
only the caller moves it takes first place, and the second place then goes to
the best of the rest instead of the second best of all. In the rehearsal that
test finds "listeners" 30-43% of the time when none of them moves.

Instead: the average response over N birds holds one caller's share, 1/N. The
caller's own response is measured on calls with exactly one crow in view.

    listeners = (average over birds - caller x mean(1/N)) / (1 - mean(1/N))

Every average is less the same average at quiet moments with as many birds
(one, or two and more). People are the unit: each person's moments are averaged
first, people with more birds count for more up to a fixed limit, and the
interval comes from 10,000 redraws of people, loners and quiet moments
included.

## Halves

Development: a quarter of people by hash, plus the people whose after-call
frames were seen while checking the sheets (39 people, 92 events before the
camera gates). Held out: 71 people, 129 events before the camera gates.

Development chooses one of three windows after the call: 0.1-0.9 s, 0.1-1.6 s,
0.3-2.3 s, by the largest estimate over its standard error, and fixes the
direction. Held-out people are scored once.

## Primary test and bar

Listeners' response on held-out people. **Holds** only if all are true:

1. the 95% interval excludes zero in the direction development chose;
2. it is at least 0.10 in log units (10% more or less movement);
3. it keeps its sign when the caller is assumed to move twice as much as lone
   callers do;
4. bird minus phantom also excludes zero;
5. lone callers are seen to move at their own calls. If they are not, the
   instrument is blind and nothing follows from a null.

**Mixed:** 1 without all of 2-5. **Null:** the interval includes zero and stays
inside +/-0.30. **Underpowered:** it includes zero and does not.

Rehearsed on quiet moments with the real people and bird counts, a 22% change
in the listeners (0.2) is found 66-80% of the time and a 35% change (0.3) 97% of
the time. Changes under about 15% would be missed.

## Controls

- Phantoms: camera shake or a person jolting at the call.
- Movement in fifth-of-a-second steps from 1.9 s before: a rise that starts
  before the call means something else moved everybody, or the sound lags.
- Lone callers: is the sound lined up with the picture, and can the instrument
  see a crow call.
- The strict version that needs no caller estimate: drop the most responsive
  bird at calls, compare with *all* birds at quiet moments. Valid whatever the
  caller does, and blind to anything under about 40%.
- The size of one caller's movement that would explain the result alone.
- `mixtures.py`: real calls laid into other clips at known times.
- `eyes.json`: 33 of 35 sampled events show two corvids in separate boxes.

## Secondary, Holm over the two

- **Kind of call:** response (caller included) at calls the American Crow
  call-type model gives at least even odds of alarm, less the other calls. The
  label is noisy and the model never saw most of these species.
- **Posture:** change in height over width of the tracked boxes at calls less
  quiet moments, where at least two birds keep their track. This includes the
  caller.

Loud against faint calls is reported beside them, outside the correction.

## What each outcome would mean

- **Holds:** the first measured receiver's response in the project. Next would
  be which calls cause it, with a fixed camera.
- **Null with lone callers seen to move:** a crow's first call after a silence
  does not visibly stir its neighbours by a third or more. Mining public video
  for receivers' reactions by movement should stop.
- **Lone callers not seen to move:** the measurement failed. Say only that.

## Already seen when this was written

Counts; movement at quiet moments only (used to set the camera gate, to drop
within-clip centring, which added noise and removed none, and to weight
people); spectrograms of 30 calls; contact sheets of 20 events that ran to
1.5 s after the call, whose people are all in development, and of 35 more that
stop at the call. In one of the 20 (development) both birds raised their heads
after the call; that is why posture is a secondary.
