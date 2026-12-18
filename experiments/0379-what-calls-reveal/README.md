# 0379 · What calls reveal

[Open the local interactive notebook](../../data/experiments/0379-what-calls-reveal/index.html)
in a browser. It works offline. The file contains all data needed to
operate the controls, eight rook excerpts, four slowed bat excerpts and a sonification of
the measured starts of sperm whale click groups. The latter uses
two synthetic notes. It contains no original whale sound.
It needs no account, collects no scores and sends nothing. The source
links in the local copy are optional. Use headphones indoors.

## Eleven results worth testing again

1. **Who calls with whom?** The closest timing match for 13 of 16
   partnered rooks was a documented mate. This uses known identities.
   Adding overlaps with two named birds gave 14. Try removing the
   last date of the smaller colony. Then listen to a single bird
   whose calls looked like a reply in the audio model.
2. **Can a rule carry from hearing to seeing?** At eight new sites
   a rule trained on 13 other sites ranked the jay response to a
   visible raptor above the response to a control bird in 88.5% of
   matched comparisons. Select wah during the encounter to see how
   much a single measurement accounts for. It reached 85.4%.
   The task of distinguishing raptor species went poorly.
3. **Can you hear both voices?** Training a network with simulated
   overlaps raised exact recognition on real marked two-bird clips
   from 113 to 165 of 383. In the recording with the false exchange,
   one identity error creates a spurious social link. The marked
   clips and the continuous-audio tests answer different questions.
   At 17.22 hours on ten withheld dates the continuous version
   ranked mates first for 6 of 16 birds.
4. **Where do the rhythms line up?** When two sperm whales start
   close together, the intervals before and after agree better in
   their real order than if one voice's intervals trade places.
   Switch the two notes in one comparison and inspect both timings.
   The mean difference in mismatch is 102 ms. Measuring the pauses
   alone retains 98 ms. The [time controls](../0391-steady-clock/)
   still allow responses to shared events.
5. **Which side could listen?** Shared timing was also strong in
   all 15 zebra finch replays. Each time, one side could hear and
   the other could never adjust. A rule based only on the two
   series of starts picked the listener in all 15. Counting all
   quick replies got 14 right. Try Replay 01 with and without
   the baseline, move the reply window and compare both
   directions in the original live session and on playback.
   Repeated birds and shared recordings limit the comparison.

6. **Which bird answered?** The true listener ranked first among
   21 birds in only 9 of 45 playbacks. It beat 70.6% of the other
   candidates, weighting each listener equally. In a separate
   two-choice task using the same recorded openings, whole
   profiles assigned both names correctly in 13 of 13 comparisons.
   [Compare just one opening](../../data/experiments/0379-what-calls-reveal/index.html#same-call)
   to see the mistakes. With two passive playbacks the evidence
   is much weaker.

7. **What does a pause mean?** In paired marmosets the first
   animal started again 7.79 percentage points less often within
   five seconds of the second starting, compared with matched
   moments. By ten seconds the difference was 0.73 points. Try
   the same comparison with recordings of animals alone. Then
   [inspect a parent’s interruption](../../data/experiments/0379-what-calls-reveal/index.html#same-phase)
   and see why the choice of comparison matters. In Case 10 the
   interrupted call itself gets counted as a return in the nearest
   control.

8. **Who’s missing?** [Select three crows](../../data/experiments/0379-what-calls-reveal/index.html#absence)
   that stayed for both conditions. The direction of change
   in their combined count separated all 11 trials. Counting
   rank 2 alone gives three false alarms. The paired comparison
   was planned and the single-trial rule was noticed afterwards.
   The birds come from just two flocks.

9. **What did the audience have in common?** In six pairs
   of ravens under attack, [compare the rate](../../data/experiments/0379-what-calls-reveal/index.html#audience)
   in two contrasting social settings. A higher rate need
   not imply more calls. Change the assumed duration limit
   to see what the study measurements allow.

10. **Which voice is which?** [Listen to an exchange](../../data/experiments/0379-what-calls-reveal/index.html#exchange)
    selected because of its labels. The winter model ordered
    all 81 cross-bird comparisons correctly, while naming 12
    of 18 individual sounds. Move the decision boundary and
    compare with a second model from other nesting days.

11. **Who calls in the gaps?** [Switch labels](../../data/experiments/0379-what-calls-reveal/index.html#between)
    on the same audio. Three selected nest calls were part of
    a five-call alternation with a male partner. Compare the
    shorter calls to another pair’s recording, then check
    how many names the acoustic model gets right among every
    candidate in each colony. Only two of 62 disjoint runs
    revealed such a hidden change of caller.

These are reanalyses of published recordings and observations.
The authors of the original studies collected the evidence. No
finding here identifies a translated utterance, a causal effect of a
specific call or a classifier ready to run on an unfamiliar crow.

## Where the rest went

| Question | Analysis | Main limit |
|---|---|---|
| What can a selection hide? | [The two surveys](../0467-hidden-speaker-changes/), [the intervening voices](../0468-the-intervening-voice/), [first encounters](../0443-new-or-returning/), [the next few calls](../0466-next-few-calls/) | The other bird may fall entirely between the marks |
| Does the audience matter? | [Removal trials](../0437-three-crows/), [measurement error](../0440-counting-errors/), [scolding](../0438-who-speaks-in-company/), [defensive calls](../0439-raven-audience/), [rates](../0441-what-a-rate-hides/) | Small groups and missing exposure time |
| Do voices carry across contexts? | [Jackdaws](../0430-contact-across-recordings/), [two calls](../0431-two-calls-two-birds/), [winter](../0432-winter-to-the-nest/), [nesting](../0433-around-the-nest-call/), [the exchange](../0434-two-nesting-females/) | Strong on a selected pair and much weaker on new types of calls |
| Is the partner link robust? | [Timing](../0340-social-timing/README.md), [five-second control](../0341-within-five-seconds/README.md), [spatial check](../0364-across-the-array/README.md) | Two captive colonies, shared locations and observer recognition |
| Can a model identify the callers? | [Continuous](../0356-continuous-rooks/README.md), [screened calls](../0357-audio-confidence/README.md), [learned weights](../0374-hearing-partners/README.md), [new dates](../0358-unheard-dates/), [unknown count](../0399-how-many-rooks/) | Even incorrect links can rank mates highly |
| Do mixtures help? | [Two voices](../0362-mixture-listener/README.md), [three voices](../0373-third-voice/README.md), [unmarked groups](../0369-find-two-voices/README.md) | Exact counts and boundaries make identification easier |
| How specific is a warning? | [Jays](../0371-seen-or-heard/README.md), [feeding](../0372-wait-to-feed/README.md), [magpie threats](../0378-which-threat/README.md) | Flock-level measurements and very few controls |
| Does a reply arrive early? | [Magpie playback](../0377-magpie-response/README.md) | Eight seconds was selected after looking. Move the time slider |
| Who was a call for? | [Bat timing](../0380-which-listener/README.md), [waveforms](../0381-who-hears-it/README.md), [frequencies](../0384-often-addressed/README.md) | Uncertain source and unequal sampling of listener pairs |
| Will a bat leave? | [Matched encounters](../0375-before-a-bat-leaves/README.md) | Early sound was weak and the start of movement was unknown |
| Do two callers share a label? | [Elephant quartets](../0382-two-callers-two-listeners/README.md), [age check](../0383-rumbles-and-age/README.md) | Only five balanced sets of four animals, some shared |
| How do two whales keep time? | [Alignment](../0388-between-the-beats/), [forecast](../0389-next-click-train/), [shared changes](../0390-phase-errors/), [pauses](../0392-coda-boundaries/) | Reused calls, five social units and one small extra date |
| Can a single listener explain shared timing? | [Live and recorded](../0396-live-and-replayed/), [direction](../0397-which-side-listens/), [independent count](../0400-which-way/), [original calls](../0401-replay-clocks/) | Known sides and automatic detection are prerequisites |
| Can a second bird predict an answer? | [Same sound](../0402-same-call/), [ordering](../0403-which-call-draws-a-reply/), [pairing](../0404-match-the-answer/), [clocks](../0405-when-the-answer-starts/) | Modest advantages, sensitive to comparison windows |
| Does a second call change the effect? | [Shared schedules](../0406-shared-schedules/), [random](../0407-the-second-call/), [natural](../0408-pairs-on-replay/), [relative timing](../0409-moving-the-answer/) | Later replies merit testing, total effect inconclusive |
| Can both sides adjust? | [Long recordings](../0410-time-to-evidence/), [body sensors](../0411-on-the-bird/), [flocks](../0412-in-a-flock/), [other birds](../0413-first-in-the-flock/), [recent history](../0414-already-calling/) | A responsive model can also pass, and the rule missed many short windows |
| Can we name a listener? | [Rank 21](../0415-which-bird-is-listening/), [controls](../0416-listener-controls/), [one opening](../0417-one-call-two-answers/), [shared timing](../0418-shared-grid/), [sound vs silence](../0419-which-start-followed-sound/) | Only two comparisons between playback listeners on the same natural sequence |
| Do reply profiles transfer in primates? | [Trios](../0420-pairs-to-trios/), [twins](../0421-twins/), [parent](../0422-which-parent/), [pulse count](../0423-one-more-pulse/) | Listener profiles changed with the partner |
| What if a parent goes quiet? | [Shift](../0424-after-an-interruption/), [match](../0425-same-point-in-the-call/), [nearest control](../0426-when-the-control-hears-the-case/), [call end](../0427-around-the-final-pulse/) | Conditioning on call structure and recent history changes the comparison |
| Can another animal delay a restart? | [Pairs and independent solo tracks](../0428-delaying-the-next-turn/), [duration](../0429-the-length-of-a-turn/) | A temporary dip in pairs was much weaker in sibling recordings |
| Do other clocks work better? | [Jackdaw departures](../0376-five-minutes-to-flight/README.md) | The audio trend did little at matched times |

## Reproduce

Run after the studies above, using the local caches. The linked
[rook-only notebook](../0359-social-notebook/README.md) explains the
voice examples and checks. The bat examples are chosen by the
middle time gap within correct and incorrect timing decisions. For
each match remove DC, use one common gain, fade two milliseconds at
each end and play back the 250 kHz samples at 31.25 kHz.

```sh
d=experiments/0379-what-calls-reveal
py=pipelines/representation/.venv-birdnet/bin/python
"$py" "$d/run.py"
"$py" -m pytest -q "$d"
node "$d/check.cjs"
```

The last command uses the existing browser test package and its
Firefox installation. With networking disabled it exercises the
chapter links, audio playback, measurements, filtering, percentages
and eleven screen widths. It checks all 465 swaps, including nine
from the additional day, and the two sonification speeds. It tests
all 75 finch decisions, both directions, replay links, window
changes, source comparisons and the possible-echo control. It also
rechecks 118 whole-session decisions, both sets of 45 ranks and
960 shared openings. The anonymous bird numbers refer to the same
21 candidates throughout the finch chapter. The build
reconstructs the finch histograms using aggregate bin counts and
weighted comparison times. It checks the jay predictions, magpie
trials and elephant measurements against their source tables. It
recomputes bat timing decisions before choosing the examples. The
marmoset chapter reconstructs all 819 matched interruptions with
10,117 comparisons and checks the independent response curves.
The crow checks exercise all seven caller subsets, the raven
duration bounds and both training conditions on the 18 calls.
The output and screenshots stay in the ignored experiment directory.

## What changed

The reader can now remove a date, inspect an individual comparison,
compare scoring rules and see where an apparent result changes
with the denominator. Use the full planned test in each linked
report before treating a selected view as evidence.
