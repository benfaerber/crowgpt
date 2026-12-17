"""Spectrogram panels for judging by eye whether the named bird is really there.

    ... review.py      writes review/sheet_XX.png and review/order.json beside the timelines
"""

import json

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
        events = json.loads((OUT / "candidates.json").read_text())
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


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    panels = Panels()
    order = panels.order()
    (FOLDER / "order.json").write_text(json.dumps(order, indent=1))
    for first in range(0, len(order), PER_SHEET):
        panels.draw(order[first:first + PER_SHEET], first, f"sheet_{first // PER_SHEET:02d}.png")
    print(len(order), "panels")


if __name__ == "__main__":
    main()
