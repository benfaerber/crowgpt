"""How much each place sounds like each of six regions, drawn: python regionmaps.py <out.png>. Writes map.json beside it. Not planned."""

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, Normalize  # noqa: E402

from dials import HERE, Contest  # noqa: E402  isort: skip
from fingerprints import ROOT, Heard  # noqa: E402
from hexvoices import Recordings, region  # noqa: E402
from outlines import Outlines  # noqa: E402
from places import HEX_KM, Albers  # noqa: E402
from regionset import Task  # noqa: E402
from rivals import Smooth  # noqa: E402

SIX = ("California", "Interior West", "Pacific Northwest", "Midwest", "South", "Northeast")
PAGE = ROOT / "promo" / "src" / "accents.json"
REACH_KM = 300
FULL = 0.7
INK, QUIET, LAND = "#191919", "#666666", "#c9c9c9"
DEPTH = LinearSegmentedColormap.from_list("depth", ["#eef1f4", "#9fc0dc", "#3d7fb8", "#0b3c6f"])


class RegionChances:
    """Every recording's chance of each region, from models that never heard its recordist, smoothed onto the page's hexagons."""

    def __init__(self):
        clips, at = Heard(), Recordings()
        if not (at.ids == np.array([r.id for r in clips.table.rows])).all():
            raise ValueError("0331's recordings no longer line up with 0326's table")
        task = Task.named("six_regions", SIX, [region(a, b) for a, b in zip(at.lat, at.lng)])
        chances = Contest(clips.person, task.label, SIX).chances(clips.heard)[-1]
        page = json.loads(PAGE.read_text())["hexagons"]
        self.centres = np.array([[h["x"], -h["y"]] for h in page], float)
        voices = at.voices(chances)
        self.layer = np.clip(Smooth(voices).predict(self.centres, REACH_KM) * voices.spread, 0, 1)

    def write(self):
        rows = [
            {"x": int(x), "y": int(-y)} | {name: round(float(v), 3) for name, v in zip(SIX, values)}
            for (x, y), values in zip(self.centres, self.layer)
        ]
        (HERE / "map.json").write_text(json.dumps({"reach_km": REACH_KM, "hexagons": rows}, separators=(",", ":")) + "\n")


class Picture:
    def __init__(self, found):
        self.found = found
        project = Albers()
        turn = np.deg2rad(np.arange(6) * 60 + 30)
        self.corner = 0.96 * HEX_KM * np.stack([np.cos(turn), np.sin(turn)], 1)
        self.borders = []
        for _, shape in Outlines(project).states:
            for ring in shape:
                x, y = project(ring[:, 1], ring[:, 0])
                self.borders.append(np.stack([x, y], 1))

    def draw(self, path):
        centres = self.found.centres
        fig, axes = plt.subplots(2, 3, figsize=(16.5, 9.8), dpi=110)
        fig.patch.set_facecolor("white")
        left, bottom = centres.min(0) - 2.5 * HEX_KM
        right, top = centres.max(0) + 2.5 * HEX_KM
        shade = Normalize(0, FULL, clip=True)
        for ax, name, values in zip(axes.ravel(), SIX, self.found.layer.T):
            ax.add_collection(LineCollection(self.borders, colors=LAND, linewidths=0.5, zorder=1))
            hexes = centres[:, None] + self.corner[None]
            ax.add_collection(PolyCollection(hexes, facecolors=DEPTH(shade(values)), edgecolors="white", linewidths=0.7, zorder=2))
            ax.set_xlim(left, right)
            ax.set_ylim(bottom, top)
            ax.set_aspect("equal")
            ax.axis("off")
            ax.set_title(f"Sounds like: {name}", loc="left", color=INK, fontsize=13, fontweight="bold", pad=18)
            ax.text(0, 1.015, f"highest {values.max():.0%}, lowest {values.min():.0%}", transform=ax.transAxes, color=QUIET, fontsize=10.5)
            key = ax.inset_axes([0.03, 0.06, 0.3, 0.028])
            key.imshow(np.linspace(0, 1, 128)[None], aspect="auto", cmap=DEPTH)
            key.axis("off")
            ax.text(0.03, 0.105, "0%", transform=ax.transAxes, color=QUIET, fontsize=9, ha="left")
            ax.text(0.33, 0.105, f"{FULL:.0%} or more", transform=ax.transAxes, color=QUIET, fontsize=9, ha="right")
        fig.text(
            0.012,
            0.012,
            "The chance a model gives each of six regions, from BirdNET's fingerprint of the calls, by models that never heard the recordist. "
            "A coin among six is 17%. Experiment 0623. A preview, not a site figure.",
            color=QUIET,
            fontsize=9.5,
        )
        fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.04, wspace=0.03, hspace=0.16)
        fig.savefig(path, facecolor="white")


if __name__ == "__main__":
    found = RegionChances()
    found.write()
    Picture(found).draw(sys.argv[1])
