"""Spectrogram panels for judging by eye whether the named bird is really there.

    ... review.py <batch>     writes review/<batch>_XX.png and review/<batch>.json beside the timelines

A batch holds the candidates that no earlier batch has shown. With `earlier` as the
batch it shows, for every raptor, any window before the onset that scored 0.1 to 0.2.
"""

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from birds import Species  # noqa: E402
from scan import OUT, SR, TIMELINES, Scanner  # noqa: E402

FOLDER = OUT / "review"
PER_SHEET = 6
BEFORE_S, AFTER_S = 6.0, 9.0


class Panels:
    """The onset in context, with what BirdNET hears in each window written underneath."""

    def __init__(self):
        self.species = Species()

    def order(self) -> list[dict]:
        shown = {e["id"] for f in FOLDER.glob("*.json") if f.stem != "earlier" for e in json.loads(f.read_text())}
        events = [e for e in json.loads((OUT / "candidates.json").read_text()) if e["id"] not in shown]
        raptors = [e for e in events if e["kind"] == "raptor"]
        songs = [e for e in events if e["kind"] == "placebo"]
        rng = np.random.default_rng(321)
        chosen = [songs[i] for i in rng.permutation(len(songs))[:len(raptors)]]
        both = raptors + chosen
        return [both[i] for i in rng.permutation(len(both))]

    def draw(self, events: list[dict], first: int, name: str):
        figure, axes = plt.subplots(len(events), 1, figsize=(15, 3.3 * len(events)))
        for i, (axis, event) in enumerate(zip(np.atleast_1d(axes), events)):
            self.panel(axis, event, first + i)
        figure.tight_layout()
        figure.savefig(FOLDER / name, dpi=75)
        plt.close(figure)

    def earlier(self) -> list[dict]:
        found = []
        for event in json.loads((OUT / "candidates.json").read_text()):
            if event["kind"] != "raptor":
                continue
            line = np.load(TIMELINES / f"r{event['id']}.npz")
            first = int(round(event["onset"] / 1.5))
            early = self.species.raptor[line["species"]] & (line["window"] < first - 1)
            if early.any():
                best = np.flatnonzero(early)[np.argmax(line["confidence"][early])]
                found.append({**event, "true_onset": event["onset"], "onset": float(line["start"][line["window"][best]]),
                              "name": self.species.common[line["species"][best]], "confidence": float(line["confidence"][best])})
        return found

    def panel(self, axis, event: dict, number: int):
        audio = Scanner.decode(event["path"])
        t0, t1 = max(0.0, event["onset"] - BEFORE_S), event["onset"] + AFTER_S
        piece = audio[int(t0 * SR):int(t1 * SR)]
        top = 3000 if "Owl" in event["name"] else 9000
        size = 4096 if "Owl" in event["name"] else 1024
        power, hz, t, _ = axis.specgram(piece + 1e-9, NFFT=size, Fs=SR, noverlap=size * 3 // 4, cmap="magma",
                                        xextent=(t0, t0 + len(piece) / SR))
        shown = 10 * np.log10(power[hz <= top] + 1e-20)
        axis.images[0].set_clim(np.percentile(shown, 30), np.percentile(shown, 99.7))
        axis.set_ylim(0, top)
        axis.axvline(event["onset"], color="cyan", lw=1.5)
        axis.axvline(event["onset"] + 3, color="cyan", lw=1.5, ls=":")
        axis.set_title(f"#{number}  {event['name']}  {event['confidence']:.2f}  (recording {event['slug']})",
                       loc="left", fontsize=12)
        axis.set_xlabel("   ".join(self.heard(event)), fontsize=9)

    def heard(self, event: dict) -> list[str]:
        line = np.load(TIMELINES / f"r{event['id']}.npz")
        out = []
        for shift in range(0, 5, 2):
            here = line["window"] == int(round(event["onset"] / 1.5)) + shift
            best = np.argsort(-line["confidence"][here])[:3]
            names = [f"{self.species.common[s]} {c:.2f}" for s, c in
                     zip(line["species"][here][best], line["confidence"][here][best])]
            out.append(f"[{event['onset'] + shift * 1.5:.1f}] " + ", ".join(names))
        return out


def main(batch: str):
    FOLDER.mkdir(parents=True, exist_ok=True)
    panels = Panels()
    order = panels.earlier() if batch == "earlier" else panels.order()
    (FOLDER / f"{batch}.json").write_text(json.dumps(order, indent=1))
    for first in range(0, len(order), PER_SHEET):
        panels.draw(order[first:first + PER_SHEET], first, f"{batch}_{first // PER_SHEET:02d}.png")
    print(len(order), "panels")


if __name__ == "__main__":
    main(sys.argv[1])
