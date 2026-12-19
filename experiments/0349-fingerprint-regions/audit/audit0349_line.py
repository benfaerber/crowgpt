"""Attack 4: the West/East label. Is it assigned as described, and does the score need the recordings near the line, or California?"""

import json

import numpy as np
from audit0349_common import HERE, Rows
from audit0349_score import EAST, WEST, Judge, Reader, Splits, labels

LINE = -102.0


def my_region(lat, lng):
    """The six regions as 0326 drew them, written again from the description of the lines."""
    if lng < -121 and lat >= 42:
        return "Pacific Northwest"
    if lng < -120 and lat < 42:
        return "California"
    if lng < -114.5 and lat < 36:
        return "California"
    if lng < LINE:
        return "Interior West"
    if lat < 37:
        return "South"
    return "Midwest" if lng < -83 else "Northeast"


class Line:
    def __init__(self):
        self.r = r = Rows()
        self.y = labels(r.side)
        self.kept = self.y >= 0
        self.region = np.array([my_region(a, b) for a, b in zip(r.lat, r.lng)])
        self.west = None

    def labels_agree(self):
        mine = np.where(np.isin(self.region, ("California", "Interior West")), "West", np.where(self.region == "Pacific Northwest", "Pacific Northwest", "East"))
        r = self.r
        return {
            "recordings": len(mine),
            "labels_that_differ_from_mine": int((mine != r.side).sum()),
            "west_is_everything_west_of_102W_but_the_northwest_coast": bool(
                ((r.side == "West") == ((r.lng < LINE) & ~((r.lng < -121) & (r.lat >= 42)))).all()
            ),
            "recordings_by_region": {name: int((self.region == name).sum()) for name in sorted(set(self.region))},
            "recordists_by_region": {name: len(set(r.person[self.region == name])) for name in sorted(set(self.region))},
        }

    def _held_out(self, rows, y=None, seed=0):
        y = self.y if y is None else y
        return Splits(self.r.person[rows], y[rows], seed=seed).held_out(self.r.heard[rows], y[rows])

    def _report(self, rows, west, y=None, draws=300):
        y = self.y if y is None else y
        judge = Judge(y[rows], self.r.person[rows], draws=draws)
        return {
            "recordings_west_east": [int((y[rows] == k).sum()) for k in (WEST, EAST)],
            "balanced": judge.balanced(west),
            "ranked": judge.ranked(west),
            "recall_west_east": judge.recall(west),
        }

    def whole(self):
        rows = self.kept
        self.west = np.full(len(self.y), np.nan)
        self.west[rows] = self._held_out(rows)
        out = self._report(rows, self.west[rows])
        out["recordists_called_right_by_region"] = {}
        for name in ("California", "Interior West", "Midwest", "South", "Northeast"):
            mine = rows & (self.region == name)
            judge = Judge(self.y[mine], self.r.person[mine], draws=2)
            out["recordists_called_right_by_region"][name] = max(judge.recall(self.west[mine]))
        return out

    def away_from_the_line(self):
        """Recordings within so many degrees of 102 W left out of training and scoring both."""
        out = {}
        for degrees in (2, 4, 6, 10):
            rows = self.kept & (np.abs(self.r.lng - LINE) >= degrees)
            out[f"{degrees}_degrees"] = self._report(rows, self._held_out(rows)) | {
                "dropped": int((self.kept & ~rows).sum())
            }
        near = self.kept & (np.abs(self.r.lng - LINE) < 6)
        out["only_those_within_6_degrees_scored_by_the_whole_model"] = self._report(near, self.west[near])
        return out

    def which_west(self):
        out = {}
        for name, rows in (
            ("California against the East", self.kept & (self.region != "Interior West")),
            ("Interior West against the East", self.kept & (self.region != "California")),
            ("Interior West against the Midwest only", self.kept & np.isin(self.region, ("Interior West", "Midwest"))),
            ("both between 36 and 44 N", self.kept & (self.r.lat >= 36) & (self.r.lat < 44)),
        ):
            out[name] = self._report(rows, self._held_out(rows))
        return out

    def learned_on_the_edges(self):
        """Learned on California and the Northeast only, scored on the Interior West against the Midwest and South."""
        r = self.r
        train = self.kept & np.isin(self.region, ("California", "Northeast"))
        test = self.kept & ~train & ~np.isin(r.person, r.person[train])
        west = Reader().fit(r.heard[train], self.y[train]).west(r.heard[test])
        return self._report(test, west)

    def by_longitude(self):
        """Mean held-out chance of West by longitude, one value per recordist per band."""
        r, out = self.r, {}
        edges = [-125, -121, -118, -114, -110, -106, -104, -102, -100, -97, -94, -90, -85, -80, -75, -70, -50]
        for a, b in zip(edges[:-1], edges[1:]):
            rows = self.kept & (r.lng >= a) & (r.lng < b)
            people = {}
            for p, w in zip(r.person[rows], self.west[rows]):
                people.setdefault(p, []).append(w)
            mean = [np.mean(v) for v in people.values()]
            out[f"{a} to {b}"] = {
                "recordists": len(mean),
                "mean_chance_of_west": round(float(np.mean(mean)), 3) if mean else None,
                "called_west": round(float(np.mean(np.array(mean) > 0.5)), 3) if mean else None,
            }
        return out

    def other_lines(self):
        """The same model asked to split one side in two at its middle longitude or latitude: is 102 W special?"""
        r, out = self.r, {}
        for side, name in ((EAST, "East"), (WEST, "West")):
            rows = self.kept & (self.y == side)
            for axis, values in (("longitude", r.lng), ("latitude", r.lat)):
                middle = float(np.median(values[rows]))
                y = np.where(values < middle, WEST, EAST)
                out[f"{name} split at its middle {axis} ({middle:.1f})"] = self._report(rows, self._held_out(rows, y), y)
        return out

    def about_the_recording(self):
        """Things no crow's voice should carry, guessed from the same fingerprint of its calls."""
        r, out = self.r, {}
        quarter = (r.month % 12) // 3
        for name, rows, y in (
            ("archive A or B", self.kept, np.where(r.archive == "A", WEST, EAST)),
            ("mp3 or not", self.kept, np.where(r.format == "mp3", WEST, EAST)),
            ("wav or m4a, archive B", self.kept & (r.archive == "B") & (r.format != "mp3"), np.where(r.format == "wav", WEST, EAST)),
            ("summer or winter", self.kept & np.isin(quarter, (0, 2)), np.where(quarter == 2, WEST, EAST)),
            ("before 2021 or after 2022", self.kept & ((r.year < 2021) | (r.year > 2022)), np.where(r.year < 2021, WEST, EAST)),
        ):
            out[name] = self._report(rows, self._held_out(rows, y), y)
        return out


if __name__ == "__main__":
    line, results = Line(), {}
    results["labels"] = line.labels_agree()
    results["whole"] = line.whole()
    results["away_from_the_line"] = line.away_from_the_line()
    results["which_west"] = line.which_west()
    results["learned_on_california_and_northeast_scored_between"] = line.learned_on_the_edges()
    results["by_longitude"] = line.by_longitude()
    results["other_lines"] = line.other_lines()
    results["about_the_recording"] = line.about_the_recording()
    (HERE / "line.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
