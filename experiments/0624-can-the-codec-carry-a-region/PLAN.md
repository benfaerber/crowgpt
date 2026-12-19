# 0624 · Plan: can the generator be told where a crow is from?

Ben, 2026-12-19: "Possible to add region to crowgpt? So I can be like make
an alarm call of a Utah crow."

Written before the gate below was run. The counts in part 1 had already been
made when this was written; nothing about the codec had been looked at.

## Part 1: is there enough to teach it? (a count)

The generator learns from `data/crowgpt/bouts-6s`. Count its American Crow
bouts by 0326's six regions and by the call-type label each carries, and
count Utah on its own. The call types are a head's guesses, not ground
truth.

## Part 2: does the codec keep the regional voice? (the gate)

A region token can only steer what the tokens can say. CrowGPT2 speaks
through EnCodec at 24 kHz, 6 kbps, eight codebooks, and its finetuned
decoder. 0349's model tells West from East 84% of the time from BirdNET's
fingerprint of a recording's calls. If a call that has been through the
codec and back no longer carries that, no token can bring it back, and the
answer is a different codec, not a training run.

Recordings: every West and Pacific Northwest recording in 0349's set and
2,000 East ones drawn with a fixed seed. For each, the same three calls
0326 embedded, cut the same way, in these versions:

| Version | What it is for |
|---|---|
| again | The call as it is, through my copy of the embedding path. Must reproduce the stored fingerprint. |
| resampled | 16 kHz to 24 kHz and back, no codec. What the route costs without the tokens. |
| codec | Through EnCodec at CrowGPT2's settings and its finetuned decoder. The question. |
| frozen | The same tokens through the stock decoder, which CrowGPT1 uses. |
| five | The first five codebooks only. The README says the generator learns nothing in the last three. |
| envelope | Noise shaped to the call's loudness. Everything but the timing destroyed. The check that the test can fail. |

Each version is scored by 0349's own model, taught on the stored
fingerprints of other recordists (0348's five folds), never on a version.
West or East, balanced, a recordist one vote, intervals from resampling
recordists. Six regions the same way, as a second reading.

## Bars, set now

- **The check works** only if `again` is within one point of the stored
  fingerprints on the same recordings, and `envelope` is under 65%.
  Otherwise nothing below is read.
- **The codec carries it**: `codec` is no more than 5 points under `again`,
  the interval on that loss excludes 10, and `codec` is over 75%.
- **The codec erases it**: `codec` is under 60%.
- Anything between is "partly", with the size of the loss.
- `five` against `codec` says whether what the generator actually learns to
  write is enough. No bar; it sizes what to expect from a trained model.

## What each answer changes

- Carried: a region token is worth a training run, which needs the GPU and
  Ben's word. The same model then judges the result: do calls made with the
  West token score West more often than calls made with the East token.
- Erased: no training run. The question becomes which codec keeps it.
- Whatever the gate says, Utah gets no token of its own unless part 1 shows
  far more than 0623 found there (45 recordings).

## Not in this plan

Training anything. Sampling from the generator. Whether a head's "alarm
call" is an alarm.
