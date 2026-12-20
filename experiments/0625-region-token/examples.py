"""Six labelled, offline examples. The selector never reads a regional verdict."""

import json
from html import escape

import numpy as np

from crowgpt.demo import _wav_data_uri
from crowgpt.progress import Run
from study import ARMS, CHECKPOINT, HERE, WORK, digest

REQUESTS = ("Interior West", "Northeast", "unknown")
RATE = 24_000
PAGE = CHECKPOINT.parent / "compare.html"


def selected(rows, ledger):
    """First eligible matched triple on each of the first two pins."""
    assert ledger["arms"] == list(ARMS)
    assert np.array_equal(rows["id"], np.arange(len(rows)))
    grid = rows.reshape(len(ledger["pins"]), ledger["per_pin"], len(ARMS))
    for pin, draws in zip(ledger["pins"][:2], grid):
        triples = draws[:, [ARMS.index(name) for name in REQUESTS]]
        eligible = ((triples["samples"] >= RATE) & (triples["isolated"] > 0)
                    & (triples["crow"] >= .5)).all(axis=1)
        if eligible.any():
            row = int(np.flatnonzero(eligible)[0])
            yield pin, row, triples[row]


def read_clip(entry, request, pin, ledger):
    draw, arm = divmod(int(entry["id"]), len(ARMS))
    batch, index = divmod(draw, ledger["batch"])
    path = WORK / "generated" / f"{batch:04d}-{arm}.npz"
    with np.load(path) as part:
        assert part["model_hash"].item() == ledger["model_hash"]
        assert part["split_hash"].item() == ledger["split_hash"]
        assert part["pin"].item() == pin and part["region"].item() == request
        assert part["ids"][index] == entry["id"]
        lengths = part["lengths"]
        start = lengths[:index].sum()
        clip = part["audio"][start:start + lengths[index]]
    assert len(clip) == entry["samples"] and np.isfinite(clip).all() and np.any(clip)
    return clip


def render(pin, row, entries, ledger):
    cards = []
    for entry, request in zip(entries, REQUESTS, strict=True):
        clip = read_clip(entry, request, pin, ledger)
        uri, _ = _wav_data_uri(clip, RATE, target_sr=None)
        name = f"crow-{int(entry['id'])}-{request.lower().replace(' ', '-')}.wav"
        cards.append(f"""<article>
          <h3>{escape(request)}</h3>
          <audio controls preload="metadata" aria-label="{escape(pin)} {escape(request)}"
            src="{uri}"></audio>
          <a download="{name}" href="{uri}">Save WAV</a> · {len(clip) / RATE:.2f} s
        </article>""")
    return (f"<section><h2>{escape(pin)} · matched row {row + 1}</h2>"
            f"<div>{''.join(cards)}</div></section>")


def main():
    with Run("0625 labelled examples", ["render"]).stage("render") as stage:
        table = HERE / "decisions.csv.gz"
        ledger = json.loads((HERE / "draws.json").read_text())
        expected = json.loads((HERE / "results.json").read_text())["inputs"]
        assert digest(table) == expected["decisions_sha256"]
        assert ledger["model_hash"] == expected["model_sha256"]
        rows = np.genfromtxt(table, delimiter=",", names=True, usecols=("id", "samples", "isolated", "crow"))
        sections = []
        for pin, row, triple in selected(rows, ledger):
            sections.append(render(pin, row, triple, ledger))
            print(pin, "row", row + 1, "ids", triple["id"].astype(int).tolist())
        if not sections:
            raise ValueError("no matched triples met the example rule")
        PAGE.write_text(TEMPLATE.replace("<!-- examples -->", "\n".join(sections)))
        stage.say(f"{len(sections) * 3} clips in {PAGE.name}")


TEMPLATE = """<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CrowGPT · American Crow region requests</title>
<style>
body{background:#f1f3ee;color:#182b26;font:1rem/1.5 system-ui,sans-serif;
     max-width:65rem;margin:3rem auto;padding:0 1.25rem}
h1{font-size:clamp(1.7rem,4vw,2.7rem);line-height:1.12;letter-spacing:-.025em;margin:.5rem 0}
p{max-width:71ch} small,h2{font:600 .85rem/1.6 ui-monospace,monospace;color:#39564b}
section{margin:2rem 0} div{display:grid;gap:.75rem;grid-template-columns:repeat(3,minmax(0,1fr))}
article{background:white;padding:1rem;border:1px solid #d4ddd6;border-radius:.75rem}
h3{margin:0}audio{width:100%;display:block;margin:.75rem 0}a{color:#075747}
@media(max-width:54rem){div{grid-template-columns:1fr}body{margin:1.5rem auto}}
</style></head><body>
<small>CrowGPT / 0625 · Generated audio · 24 kHz</small>
<h1>One microphone, three region requests</h1>
<p>Each row uses the same microphone setting and random draw. Only the requested
region changes. Utah shares Interior West. These are synthetic American Crow
bouts with no verified alarm label. “Unknown” asks for an unspecified region.</p>
<!-- examples -->
<p>Each row is the first triple on that microphone with at least one second per
clip and isolated calls scoring at least 0.5 for American Crow (median per clip).
Regional predictions played no role in selection. Playback levels are peak matched.</p>
</body></html>
"""


if __name__ == "__main__":
    main()
