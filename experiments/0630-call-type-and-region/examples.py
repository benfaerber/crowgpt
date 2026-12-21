"""Six labelled synthetic examples. No scoring, rerolls by sound or human grading."""

import base64
from html import escape

import numpy as np

from crowgpt.pages.base import _peaks, _wav_data_uri
from crowgpt.progress import Run
from grid import BATCH, CELLS, DRAWS, SEEDS, batches, ledger, verify
from joint import CHECKPOINT, PIN

PLACES = ("California", "Interior West", "Northeast")
CALLS = {"alarm call": "Caw", "begging": "Begging call"}
RATE = 24000
OUT = CHECKPOINT.parent / "samples" / "examples"


def select(manifest):
    """Use only duration. A common row preserves all six matched draws."""
    jobs = list(batches())
    for block, seed in enumerate(SEEDS):
        options = {}
        for place in PLACES:
            for call in CALLS:
                job = jobs[block * len(CELLS) + CELLS.index((call, place))]
                with np.load(DRAWS / job[0]) as data:
                    verify(data, manifest, job)
                    options[place, call] = (job[0], data["lengths"])
        enough = np.stack([v[1] >= RATE for v in options.values()]).all(0)
        if enough.any():
            i = int(np.flatnonzero(enough)[0])
            clips = {}
            for cell, (key, lengths) in options.items():
                with np.load(DRAWS / key) as data:
                    begin = lengths[:i].sum()
                    samples = data["audio"][begin:begin + lengths[i]]
                    assert np.isfinite(samples).all() and np.any(samples)
                    clips[cell] = samples
            return seed, i, clips
    raise ValueError("No common row cleared the length threshold")


def render(place, call, audio):
    label = escape(f"{place} · {CALLS[call]}")
    uri, norm = _wav_data_uri(audio, RATE, target_sr=None)
    name = f"{place}-{CALLS[call]}.wav".lower().replace(" ", "-")
    (OUT / name).write_bytes(base64.b64decode(uri.split(",", 1)[1]))
    strokes = " ".join(f"M{i * 3 + 1},{25 - y * 24:.1f}v{max(1, y * 48):.1f}"
                       for i, y in enumerate(_peaks(norm, 100)))
    return f"""<article>
    <h3>{CALLS[call]} <span>{len(audio) / RATE:.2f} s</span></h3>
    <svg aria-hidden="true" viewBox="0 0 300 50"><path d="{strokes}"/></svg>
    <audio preload="metadata" controls aria-label="{label}" src="{uri}"></audio>
    <a download="{name}" href="{uri}">Save WAV</a></article>"""


def main():
    with Run("0630 labelled examples", ["render"]).stage("render") as stage:
        manifest = ledger()
        seed, pos, clips = select(manifest)
        OUT.mkdir(parents=True, exist_ok=True)
        sections = []
        for place in PLACES:
            title = place if place != "Interior West" else "Interior West (includes Utah)"
            row = "".join(render(place, t, clips[place, t]) for t in CALLS)
            sections.append(f"<section><h2>{title}</h2><div>{row}</div></section>")
        page = TEMPLATE.replace("<!-- examples -->", "".join(sections)).replace(
            "<!-- settings -->", f"{PIN} · batch seed {seed} · position {pos + 1} of {BATCH}")
        (OUT / "index.html").write_text(page)
        stage.say(f"Six matched examples at seed {seed}, position {pos + 1}")
        print(stage.run.state["render"]["note"])


TEMPLATE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>CrowGPT · California and two other regions</title>
<style>
body{background:#f5f4ec;color:#172d31;font:16px/1.5 system-ui,sans-serif;margin:0}
main{max-width:850px;margin:auto;padding:clamp(16px,4vw,44px)}
h1,h2,h3,p{margin:0}h1{font:normal clamp(30px,5vw,48px)/1.2 Georgia,serif;letter-spacing:-.03em}
p{margin:.8em 0;max-width:70ch}h2{font-size:1.2rem;margin:1.6rem 0 .5rem}
h3{font-weight:600;font-size:1rem}small,span{color:#476268}span{float:right;font-weight:400}
div{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(270px,100%),1fr));gap:1rem}
article{background:white;border:1px solid #ced8d2;border-radius:12px;padding:1rem}
audio,svg{width:100%;display:block;margin:.6rem 0}svg{stroke:#137c72;stroke-width:1.9}
article+article svg{stroke:#a35c38}a{color:#16595a;font-size:.88rem}
</style>
<main>
<small>CrowGPT · 0630 · Synthetic American Crow</small>
<h1>Two call types in three regions</h1>
<p>Compare across a row to change the call type, or down a column to change the
region. These labels show the requests. “Caw” uses CawDex’s broad “alarm call”
label. It doesn’t establish what the call means.</p>
<small><!-- settings --></small>
<!-- examples -->
<p>The microphone setting and random draws are matched. This is the first
row where all six clips lasted at least a second. Each clip is peak-normalized.
The waveforms show relative loudness over each clip’s own duration.</p>
</main>
<script>
document.addEventListener("play", e => {
  for (const player of document.querySelectorAll("audio")) if (player !== e.target) player.pause()
}, true)
</script></html>"""


if __name__ == "__main__":
    main()
