"""Part B: are the coast's recordings busier, so that overlapping callers fill the gaps between harmonics?"""

import json

import numpy as np
from audit0345_data import ARCHIVES, HERE, AuditRows, by_archive, show
from measure import extracted

PAIRS = ("coast against East", "coast against West", "West against East")


class Crowd:
    """How busy each whole recording is: sound events a minute, and the share of them that stand alone."""

    def __init__(self):
        self.rows = rows = AuditRows()
        cut = extracted()
        events = np.array([cut[int(i)]["events"] for i in rows.ids], float)
        alone = np.array([cut[int(i)]["isolated"] for i in rows.ids], float)
        seconds = np.array([cut[int(i)]["seconds"] for i in rows.ids], float)
        quiet = np.array([cut[int(i)]["gap_seconds"] for i in rows.ids], float)
        self.views = {
            "events a minute": 60 * events / seconds,
            "share of events that stand alone": alone / np.maximum(events, 1),
            "share of the recording that is quiet gaps": quiet / seconds,
        }
        self.pairs = {k: v for k, v in rows.planned_pairs().items() if k in PAIRS}

    def _places(self, values, keep=None):
        return {name: by_archive(self.rows, values, a, b, keep) for name, (a, b) in self.pairs.items()}

    def thirds(self, by):
        r, third = self.rows, np.zeros(len(self.rows), int)
        for archive in ARCHIVES:
            mine = r.archive == archive
            low, high = np.percentile(by[mine], [100 / 3, 200 / 3])
            third[mine] = (by[mine] > low).astype(int) + (by[mine] > high).astype(int)
        return {
            name: self._places(r.harmonic, third == n)
            for n, name in enumerate(("lowest third", "middle third", "highest third"))
        }

    def report(self):
        east = self.rows.east
        return {
            "by_place": {name: self._places(view) for name, view in self.views.items()},
            "correlation_with_contrast_in_the_east": {
                name: round(float(np.corrcoef(view[east], self.rows.harmonic_raw[east])[0, 1]), 3)
                for name, view in self.views.items()
            },
            "contrast_within_thirds": {name: self.thirds(view) for name, view in self.views.items()},
        }


def main():
    found = Crowd().report()
    (HERE / "audit0345_crowd.json").write_text(json.dumps(found, indent=1) + "\n")
    print("## by place")
    for view, places in found["by_place"].items():
        for name, gap in places.items():
            show(f"{view} / {name}", gap)
    print("## correlation with contrast in the East", found["correlation_with_contrast_in_the_east"])
    for view, thirds in found["contrast_within_thirds"].items():
        print("## contrast within thirds of", view)
        for third, places in thirds.items():
            for name, gap in places.items():
                show(f"{third} / {name}", gap)


if __name__ == "__main__":
    main()
