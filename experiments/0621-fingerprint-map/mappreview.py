"""A picture of map.json for looking at: python mappreview.py <out.png>. Not part of the experiment's numbers."""

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, Normalize  # noqa: E402

from mapvoices import HERE  # noqa: E402  isort: skip
from outlines import Outlines  # noqa: E402
from places import HEX_KM, Albers, HexGrid  # noqa: E402

INK, QUIET, LAND = "#191919", "#666666", "#c9c9c9"
ENDS = LinearSegmentedColormap.from_list("ends", ["#2166ac", "#efefef", "#b2182b"])


class Panel:
    """One layer of the map: which values, what the two ends of the colour mean, and the line under the title."""

    def __init__(self, title, note, values, low, high, middle=0.0, reach=None):
        self.title, self.note, self.values, self.low, self.high = title, note, values, low, high
        self.middle = middle
        self.reach = reach or float(np.nanpercentile(abs(values - middle), 95))

    def colours(self):
        found = ENDS(Normalize(self.middle - self.reach, self.middle + self.reach, clip=True)(np.nan_to_num(self.values)))
        found[~np.isfinite(self.values)] = (1, 1, 1, 0)
        return found


class Picture:
    def __init__(self):
        chart = json.loads((HERE / "map.json").read_text())["hexagons"]
        self.found = json.loads((HERE / "results.json").read_text())["redrawn"]
        grid, project = HexGrid(), Albers()
        self.centres = np.array([grid.centre((h["q"], h["r"])) for h in chart])
        self.side = np.array([h["side"] for h in chart])
        self.layer = {
            name: np.array([np.nan if h[name] is None else h[name] for h in chart])
            for name in chart[0]
            if name not in ("q", "r", "side", "voices")
        }
        turn = np.deg2rad(np.arange(6) * 60 + 30)
        self.corner = 0.96 * HEX_KM * np.stack([np.cos(turn), np.sin(turn)], 1)
        self.borders = []
        for _, shape in Outlines(project).states:
            for ring in shape:
                x, y = project(ring[:, 1], ring[:, 0])
                self.borders.append(np.stack([x, y], 1))

    def _agree(self, frame, view, k=0):
        return self.found[frame][view]["agreement"][k][0] + 1e-9

    def _towards_west(self, values):
        west, east = values[self.side == "West"].mean(), values[self.side == "East"].mean()
        return values if west > east else -values

    def _inside(self, values):
        out = values.copy()
        for s in np.unique(self.side):
            out[self.side == s] -= values[self.side == s].mean()
        return out

    def panels(self):
        g = self.layer
        return [
            Panel("Pitch, the map on the site", f"two halves of the recordists agree {self._agree('continent', 'pitch'):.2f}", -g["pitch"], "higher", "lower"),
            Panel("Fingerprint, its first map", f"agree {self._agree('continent', 'fingerprint'):.2f}", self._towards_west(g["fingerprint_1"]), "east end", "west end"),
            Panel("How western a place sounds", "to a model that never heard its state; Northwest coast left out", g["sounds_western_fingerprint"], "eastern", "western", middle=0.5, reach=0.5),
            Panel("Pitch, each side's average taken off", f"agree {self._agree('within_a_side', 'pitch'):.2f}", -self._inside(g["pitch"]), "higher", "lower"),
            Panel("Fingerprint inside a side, first map", f"agree {self._agree('within_a_side', 'fingerprint'):.2f}", g["fingerprint_within_side_1"], "one end", "other end"),
            Panel("Fingerprint inside a side, second map", f"agree {self._agree('within_a_side', 'fingerprint', 1):.2f}", g["fingerprint_within_side_2"], "one end", "other end"),
        ]

    def draw(self, path):
        fig, axes = plt.subplots(2, 3, figsize=(16.5, 9.6), dpi=110)
        fig.patch.set_facecolor("white")
        left, bottom = self.centres.min(0) - 2.5 * HEX_KM
        right, top = self.centres.max(0) + 2.5 * HEX_KM
        for ax, panel in zip(axes.ravel(), self.panels()):
            ax.add_collection(LineCollection(self.borders, colors=LAND, linewidths=0.5, zorder=1))
            hexes = self.centres[:, None] + self.corner[None]
            drawn = np.isfinite(panel.values)
            ax.add_collection(PolyCollection(hexes[drawn], facecolors=panel.colours()[drawn], edgecolors="white", linewidths=0.7, zorder=2))
            ax.set_xlim(left, right)
            ax.set_ylim(bottom, top)
            ax.set_aspect("equal")
            ax.axis("off")
            ax.set_title(panel.title, loc="left", color=INK, fontsize=13, fontweight="bold", pad=18)
            ax.text(0, 1.015, panel.note, transform=ax.transAxes, color=QUIET, fontsize=10.5)
            key = ax.inset_axes([0.03, 0.06, 0.3, 0.028])
            key.imshow(np.linspace(0, 1, 128)[None], aspect="auto", cmap=ENDS)
            key.axis("off")
            ax.text(0.03, 0.105, panel.low, transform=ax.transAxes, color=QUIET, fontsize=9, ha="left")
            ax.text(0.33, 0.105, panel.high, transform=ax.transAxes, color=QUIET, fontsize=9, ha="right")
        fig.text(0.012, 0.012, "Hexagons 105 km across with eight or more voices. Experiment 0621. A preview, not a site figure.", color=QUIET, fontsize=9.5)
        fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.04, wspace=0.03, hspace=0.16)
        fig.savefig(path, facecolor="white")


if __name__ == "__main__":
    Picture().draw(sys.argv[1])
