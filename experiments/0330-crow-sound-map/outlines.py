"""State, province and lake outlines, projected, thinned and written as SVG paths."""

import json

import numpy as np
from places import ROOT

SOURCE = ROOT / "data" / "research" / "map-outlines"
TOLERANCE_KM = 3.5


def rings(geometry):
    shapes = geometry["coordinates"]
    if geometry["type"] == "Polygon":
        shapes = [shapes]
    return [np.asarray(ring)[:, :2] for shape in shapes for ring in shape]


def thin(points, tolerance):
    """Douglas-Peucker without recursion."""
    keep = np.zeros(len(points), dtype=bool)
    keep[[0, -1]] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        line, rest = points[b] - points[a], points[a + 1 : b] - points[a]
        length = np.hypot(*line)
        away = (
            np.hypot(*rest.T)
            if length == 0
            else np.abs(line[0] * rest[:, 1] - line[1] * rest[:, 0]) / length
        )
        far = int(away.argmax())
        if away[far] > tolerance:
            middle = a + 1 + far
            keep[middle] = True
            stack += [(a, middle), (middle, b)]
    return points[keep]


def inside(ring, lng, lat):
    x, y = ring.T
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    crosses = (y > lat) != (y2 > lat)
    with np.errstate(divide="ignore", invalid="ignore"):
        at = (x2 - x) * (lat - y) / (y2 - y) + x
    return bool((crosses & (lng < at)).sum() % 2)


class Outlines:
    COUNTRIES = ("US", "CA")

    def __init__(self, project):
        self.project = project
        self.states = [
            (f["properties"]["name"], rings(f["geometry"]))
            for f in self._features("ne_50m_admin_1_states_provinces")
            if f["properties"]["iso_a2"] in self.COUNTRIES
        ]
        self.neighbours = [
            ("Mexico", rings(f["geometry"]))
            for f in self._features("ne_50m_admin_0_countries")
            if f["properties"]["ADMIN"] == "Mexico"
        ]
        self.lakes = [
            (f["properties"]["name"], rings(f["geometry"]))
            for f in self._features("ne_50m_lakes")
            if f["properties"]["scalerank"] <= 1
        ]

    @staticmethod
    def _features(name):
        return json.loads((SOURCE / f"{name}.geojson").read_text())["features"]

    def state_of(self, lat, lng):
        for name, shape in self.states:
            if sum(inside(ring, lng, lat) for ring in shape) % 2:
                return name
        return None

    def path(self, shapes, box):
        left, top, right, bottom = box
        parts = []
        for _, shape in shapes:
            for ring in shape:
                x, y = self.project(ring[:, 1], ring[:, 0])
                y = -y
                if x.max() < left or x.min() > right or y.max() < top or y.min() > bottom:
                    continue
                if max(np.ptp(x), np.ptp(y)) < 4 * TOLERANCE_KM:
                    continue
                points = thin(np.stack([x, y], 1), TOLERANCE_KM)
                parts.append("M" + "L".join(f"{a:.0f},{b:.0f}" for a, b in points) + "Z")
        return "".join(parts)
