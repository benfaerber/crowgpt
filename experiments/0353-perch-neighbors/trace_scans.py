"""Measure the straight grey lines in the original Figure S5 panel A."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]


import itertools
import json

import numpy as np
from PIL import Image
from rooks import DATA
from scipy.ndimage import map_coordinates

# Approximate letter centres read directly from the original 1024px panel.
# Coordinates in the image, with origin at the upper left.
CENTERS = {
    "Balbo": (354, 149),
    "Bashir": (534, 816),
    "Braad": (565, 372),
    "Brain": (279, 670),
    "Elie": (862, 492),
    "Feisty": (944, 435),
    "Gigi": (574, 870),
    "Jolene": (84, 380),
    "Jonas": (191, 480),
    "Kafka": (250, 758),
    "Merlin": (137, 531),
    "Osiris": (150, 359),
    "Pomme": (370, 746),
    "Siobhan": (396, 658),
    "Tom": (835, 427),
}
FEMALE = {"Braad", "Feisty", "Gigi", "Jolene", "Jonas", "Pomme", "Siobhan"}


def ink(panel, first, second, radius=3):
    """Integrate darkness perpendicular to the line at points away from endpoint text."""
    row = np.asarray(CENTERS[first])
    col = np.asarray(CENTERS[second])
    v = col - row
    d = np.linalg.norm(v)
    perp = np.array([-v[1], v[0]]) / d
    margin = min(0.38, max(0.1, 38 / d))
    mid = row + v * np.linspace(margin, 1 - margin, 301)[:, None]
    strip = mid[:, None, :] + perp * np.arange(-radius, radius + 0.1, 0.25)[None, :, None]
    levels = map_coordinates(panel, [strip[:, :, 1], strip[:, :, 0]], order=1)
    return np.quantile(levels.sum(1) / 4, [0.2, 0.5, 0.8])


# The two figures are independent of the call-timing statistics. In the densest
# parts of the graph a line can run through an intermediate label, e.g.
# Gigi to Osiris via Siobhan. Include even weak partial traces for review.
AMBIGUOUS = (
    "Feisty-Osiris",
    "Gigi-Jonas",
    "Kafka-Osiris",
    "Gigi-Osiris",
    "Bashir-Osiris",
    "Gigi-Jolene",
    "Gigi-Merlin",
    "Kafka-Tom",
    "Brain-Siobhan",
)
OUT = DATA / "experiments" / HERE.name
# Five number summaries read from the axes of panel B, female then male.
DEGREE = [[0, 5.5, 9, 9, 11], [7, 8.5, 9, 9.25, 13]]
BETWEEN = [[0, 0.0059, 0.0102, 0.0115, 0.0583], [0.005, 0.0173, 0.0235, 0.0287, 0.0816]]
TRIANGLES = [[0, 0.699, 0.806, 0.833, 0.833], [0.611, 0.618, 0.694, 0.735, 0.857]]
CLOSE = [[0, 0.638, 0.765, 0.765, 0.867], [0.684, 0.745, 0.765, 0.777, 1]]


def five_numbers(x):
    female = np.array([k in FEMALE for k in CENTERS])
    return np.stack([np.quantile(x[a], [0, 0.25, 0.5, 0.75, 1]) for a in (female, ~female)])


def verify(a):
    deg = a.sum(1)
    if not np.allclose(five_numbers(deg), DEGREE):
        return False
    # The degree-13 bird joins all other non-isolates. Hence every reachable
    # non-edge has shortest path length two. Each shared intermediary gets
    # an equal share of that pair's betweenness.
    paths = a @ a
    two = (a == 0) & (paths > 0) & ~np.eye(len(a), dtype=bool)
    assert np.all((deg == 0) | (deg + two.sum(1) == 13))
    between = np.diag(a @ (two / np.maximum(1, paths)) @ a) / (14 * 13)
    cc = np.diag(paths @ a) / np.maximum(1, deg * (deg - 1))
    close = np.where(deg > 0, 13 / (26 - deg), 0)
    return (
        np.allclose(five_numbers(between), BETWEEN, atol=0.0003)
        and np.allclose(five_numbers(cc), TRIANGLES, atol=0.002)
        and np.allclose(five_numbers(close), CLOSE, atol=0.002)
    )


def reconstruct(edges):
    nodes = list(CENTERS)
    a = np.zeros((len(nodes), len(nodes)))
    for key, (link, _) in edges.items():
        i, j = map(nodes.index, key.split("-"))
        a[i, j] = a[j, i] = link
    possible = []
    for bits in itertools.product((0, 1), repeat=len(AMBIGUOUS)):
        for key, bit in zip(AMBIGUOUS, bits):
            i, j = map(nodes.index, key.split("-"))
            a[i, j] = a[j, i] = bit
        if verify(a):
            possible.append(bits)
    if len(possible) != 1:
        raise ValueError(f"Found {len(possible)} compatible graphs")
    for key, bit in zip(AMBIGUOUS, possible[0]):
        edges[key][0] = bit
    return edges


def main():
    raw = DATA / "experiments" / "0340-social-timing" / "f-000.png"
    rgb = np.asarray(Image.open(raw).convert("RGB"))
    assert rgb.shape == (1024, 1024, 3)
    # Count only neutral ink, excluding coloured node labels.
    panel = np.where(np.ptp(rgb, axis=-1) <= 3, 1 - rgb.mean(axis=-1) / 255, 0)
    edges = {}
    for a, b in itertools.combinations(CENTERS, 2):
        lo, mid, hi = ink(panel, a, b)
        link = bool(mid > 0.2)
        print(f"{a:8} {b:8}", "+" if link else " ", f"{lo:.2f} {mid:.2f} {hi:.2f}")
        edges[a + "-" + b] = [int(link), round(float(mid), 3)]
    edges = reconstruct(edges)
    print("Edges", sum(r[0] for r in edges.values()))
    print("Corrections", [k for k, (link, w) in edges.items() if (w > 0.2) != bool(link)])
    OUT.mkdir(exist_ok=True)
    (OUT / "edges.json").write_text(json.dumps(edges, indent=2) + "\n")


if __name__ == "__main__":
    main()
