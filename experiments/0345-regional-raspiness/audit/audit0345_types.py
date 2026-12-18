"""Part B: call types, season and whether the measured sounds are crows at all."""

import json

import numpy as np
from audit0345_data import ARCHIVES, HERE, AuditRows, by_archive, show
from extract import Detections
from measure import EMBEDDED, stored

PAIRS = ("coast against East", "coast against West", "West against East")
TYPES = ("call", "alarm call", "begging", "song", "flight call")
WINTER, SUMMER = (11, 12, 1, 2), (5, 6, 7, 8)


class TypeStudy:
    def __init__(self):
        self.rows = rows = AuditRows()
        detections = Detections()
        tallies = [detections.types[int(i)] for i in rows.ids]
        total = np.array([max(1, sum(t.values())) for t in tallies], float)
        self.share = {name: np.array([t[name] for t in tallies]) / total for name in TYPES}
        self.plain = np.array([detections.mostly_plain(int(i)) for i in rows.ids])
        heard = stored(EMBEDDED)
        self.crow = np.array([heard.get(int(i), {}).get("crow", np.nan) for i in rows.ids])
        self.pairs = {k: v for k, v in rows.planned_pairs().items() if k in PAIRS}

    def _places(self, values, keep=None):
        return {name: by_archive(self.rows, values, here, there, keep) for name, (here, there) in self.pairs.items()}

    def mix(self):
        """The share of each recording's typed detections that are each type, place against place."""
        out = {name: self._places(share) for name, share in self.share.items()}
        out["mostly plain calls"] = self._places(self.plain.astype(float))
        return out

    def levels(self):
        r, out = self.rows, {}
        for name, mask in (("coast", r.coast), ("West", r.west), ("East", r.east)):
            out[name] = {
                "recordings": int(mask.sum()),
                "mostly_plain": round(float(self.plain[mask].mean()), 3),
                **{f"share_{k}": round(float(v[mask].mean()), 3) for k, v in self.share.items()},
                "crow_score_median": round(float(np.nanmedian(self.crow[mask])), 3),
                "crow_score_under_half": round(float((self.crow[mask] < 0.5).mean()), 3),
                "crow_score_missing": int(np.isnan(self.crow[mask]).sum()),
            }
        return out

    def within_types(self):
        h = self.rows.harmonic
        return {
            "mostly plain calls": self._places(h, self.plain),
            "not mostly plain calls": self._places(h, ~self.plain),
            "no begging detected": self._places(h, self.share["begging"] == 0),
            "no begging and no song detected": self._places(h, (self.share["begging"] == 0) & (self.share["song"] == 0)),
            "every typed detection a plain call": self._places(h, self.share["call"] == 1),
            "every typed detection an alarm call": self._places(h, self.share["alarm call"] == 1),
        }

    def within_crow_scores(self):
        h = self.rows.harmonic
        return {
            "single calls scored 0.5 or more as American Crow": self._places(h, self.crow >= 0.5),
            "single calls scored 0.9 or more as American Crow": self._places(h, self.crow >= 0.9),
            "single calls scored under 0.5": self._places(h, self.crow < 0.5),
            "crow score itself": self._places(self.crow),
        }

    def seasons(self):
        r, h, month = self.rows, self.rows.harmonic, self.rows.month
        winter, summer = np.isin(month, WINTER), np.isin(month, SUMMER)
        out = {
            "November to February": self._places(h, winter),
            "May to August": self._places(h, summer),
            "December and January": self._places(h, np.isin(month, (12, 1))),
            "November to February, as measured": self._places(r.harmonic_raw, winter),
            "November to February, no begging detected": self._places(h, winter & (self.share["begging"] == 0)),
            "November to February, mostly plain calls": self._places(h, winter & self.plain),
        }
        out["coast_recordings_by_month"] = {
            a: [int(((month == m) & r.coast & (r.archive == a)).sum()) for m in range(1, 13)] for a in ARCHIVES
        }
        out["coast_people_by_month"] = {
            a: [len(set(r.person[(month == m) & r.coast & (r.archive == a)])) for m in range(1, 13)] for a in ARCHIVES
        }
        out["each_month_coast_against_east"] = {
            str(m): by_archive(r, h, r.coast, r.east, month == m)["both"] for m in range(1, 13)
        }
        return out

    def winter_against_summer(self):
        """Inside each place: winter minus summer, on the measure as it came, since season was taken out of the other."""
        r, month = self.rows, self.rows.month
        winter, summer = np.isin(month, WINTER), np.isin(month, SUMMER)
        return {
            name: by_archive(r, r.harmonic_raw, mask & winter, mask & summer)
            for name, mask in (("coast", r.coast), ("West", r.west), ("East", r.east))
        }


def main():
    study = TypeStudy()
    found = {
        "levels": study.levels(),
        "mix": study.mix(),
        "within_types": study.within_types(),
        "within_crow_scores": study.within_crow_scores(),
        "seasons": study.seasons(),
        "winter_minus_summer_as_measured": study.winter_against_summer(),
    }
    (HERE / "audit0345_types.json").write_text(json.dumps(found, indent=1) + "\n")
    print("## levels")
    for name, level in found["levels"].items():
        print(" ", name, level)
    for section in ("mix", "within_types", "within_crow_scores"):
        print("##", section)
        for part, places in found[section].items():
            for name, gap in places.items():
                show(f"{part} / {name}", gap)
    print("## seasons")
    for part, places in found["seasons"].items():
        if part.startswith("coast_"):
            print(" ", part, places)
        elif part.startswith("each_month"):
            for month, gap in places.items():
                print(f"  month {month}: {gap}")
        else:
            for name, gap in places.items():
                show(f"{part} / {name}", gap)
    print("## winter minus summer, as measured")
    for name, gap in found["winter_minus_summer_as_measured"].items():
        show(name, gap)


if __name__ == "__main__":
    main()
