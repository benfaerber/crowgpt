"""Build the map as one HTML file that opens without a server."""

import json
from collections import Counter

import numpy as np
from outlines import Outlines
from places import FEWEST_PEOPLE, HERE, HEX_KM, MEASURES, OUT, Places
from voices import Voices

BOX = (-2620, -2080, 2960, 1560)
TYPICAL, RANDOM = 3, 3
SURE, CLEAR_DB = 0.5, 22
ORDER = (
    "Pacific Northwest",
    "California",
    "Interior West",
    "Midwest",
    "South",
    "Northeast",
)


class MapBuilder:
    def __init__(self):
        self.places = Places()
        self.table = self.places.table
        self.outlines = Outlines(self.places.project)
        self.voices = Voices()
        self.rng = np.random.default_rng(330)
        self.by_cell = self.places.pooled(self.places.cells)
        self.by_region = self.places.pooled(self.places.regions)
        self.state = [self.outlines.state_of(r.lat, r.lng) for r in self.table.rows]

    def values(self, pooled, key):
        out = {}
        for m in MEASURES:
            pool = pooled[m.key]
            if key not in pool.groups:
                continue
            middle, error = pool.estimate(key)
            out[m.key] = {
                "value": round(float(m.natural(middle)), 2),
                "low": round(float(m.natural(middle - 1.96 * error)), 2),
                "high": round(float(m.natural(middle + 1.96 * error)), 2),
                "shade": round((middle - pool.centre) / pool.person_sd, 3),
                "people": len(pool.groups[key]),
            }
        return out

    def _one_each(self, order):
        seen, out = set(), []
        for i in order:
            if self.table.person[i] not in seen:
                seen.add(self.table.person[i])
                out.append(int(i))
        return out

    def typical(self, members, pooled, key, n):
        """Clear recordings nearest this place's own averages."""
        members = members[self.places.snr[members] >= CLEAR_DB]
        distance = np.zeros(len(members))
        for m in MEASURES[:3]:
            pool = pooled[m.key]
            gap = self.places.clean[members, m.column] - pool.estimate(key)[0]
            distance += np.nan_to_num((gap / pool.person_sd) ** 2, nan=9.0)
        return self._one_each(members[np.argsort(distance, kind="stable")])[:n]

    def sounds(self, members, pooled, key):
        members = members[self.places.crow[members] >= SURE]
        typical = self.typical(members, pooled, key, TYPICAL)
        rest = [i for i in self._one_each(self.rng.permutation(members)) if i not in typical]
        clip = lambda i: self.voices.clip(self.table.rows[i])
        return {
            "typical": [clip(i) for i in typical],
            "random": [clip(i) for i in rest[:RANDOM]],
        }

    def hexagons(self):
        cells = np.array(self.places.cells)
        left, top, right, bottom = BOX
        out = []
        for cell in sorted(set(self.places.cells)):
            members = np.flatnonzero((cells == cell).all(1))
            x, y = self.places.grid.centre(cell)
            if not (left < x < right and top < -y < bottom):
                continue
            states = Counter(s for i in members if (s := self.state[i]))
            item = {
                "x": round(x),
                "y": round(-y),
                "name": " / ".join(s for s, _ in states.most_common(2)) or "Outside the US and Canada",
                "people": len(np.unique(self.table.person[members])),
                "recordings": len(members),
                "values": self.values(self.by_cell, cell),
            }
            if "pitch" in item["values"]:
                item |= self.sounds(members, self.by_cell, cell)
            out.append(item)
        return out

    def regions(self):
        where = np.array(self.places.regions)
        return [
            {
                "name": name,
                "values": self.values(self.by_region, name),
                "people": len(np.unique(self.table.person[where == name])),
            }
            | self.sounds(np.flatnonzero(where == name), self.by_region, name)
            for name in ORDER
        ]

    def averages(self):
        out = {}
        for m in MEASURES:
            pool = self.by_cell[m.key]
            steps = [pool.centre + k * pool.person_sd for k in (-0.6, 0, 0.6)]
            out[m.key] = [round(float(m.natural(s)), 2) for s in steps]
        return out

    def data(self):
        return {
            "box": BOX,
            "size": HEX_KM,
            "fewest": FEWEST_PEOPLE,
            "recordings": len(self.table.rows),
            "people": len(np.unique(self.table.person)),
            "scale": self.averages(),
            "land": self.outlines.path(self.outlines.states, BOX),
            "neighbours": self.outlines.path(self.outlines.neighbours, BOX),
            "lakes": self.outlines.path(self.outlines.lakes, BOX),
            "hexagons": self.hexagons(),
            "regions": self.regions(),
        }


def main():
    data = MapBuilder().data()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "map.json").write_text(json.dumps(data))
    page = (HERE / "page.html").read_text()
    text = json.dumps(data).replace("</", "<\\/")
    (OUT / "crow-sound-map.html").write_text(page.replace("/*DATA*/null", text))
    filled = [h for h in data["hexagons"] if h["values"]]
    print(len(filled), "hexagons with enough people,", len(data["hexagons"]), "in view")
    print(data["recordings"], "recordings,", data["people"], "people", data["scale"])
    for r in data["regions"]:
        print(r["name"], r["people"], {k: v["value"] for k, v in r["values"].items()})


if __name__ == "__main__":
    main()
