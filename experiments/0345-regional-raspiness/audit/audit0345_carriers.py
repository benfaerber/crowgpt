"""Part B: is the rough coast a few people, one hexagon or one city?"""

import json
from collections import Counter

import numpy as np
from audit0345_data import ARCHIVES, HERE, AuditRows, PersonGap, by_archive, show

CITY_DEGREES = 0.5


class Carriers:
    def __init__(self, rows):
        self.rows = rows
        self.values = rows.harmonic
        self.cell = np.array([f"{q}:{s}" for q, s in rows.cell])
        self.city = np.array(
            [f"{np.floor(a / CITY_DEGREES) * CITY_DEGREES:.1f},{np.floor(b / CITY_DEGREES) * CITY_DEGREES:.1f}"
             for a, b in zip(rows.lat, rows.lng)]
        )

    def _person_means(self, keep):
        r = self.rows
        people, who = np.unique(r.person[keep], return_inverse=True)
        return people, np.bincount(who, self.values[keep]) / np.bincount(who), np.bincount(who)

    def without_the_most_recorded(self, counts=(5, 10, 20)):
        """The coast against the East with the coast's most-recorded people taken out."""
        r, out = self.rows, {}
        tally = Counter(r.person[r.coast])
        ranked = [p for p, _ in tally.most_common()]
        out["recordings_by_the_coast's_ten_most_recorded_people"] = [n for _, n in tally.most_common(10)]
        out["coast_recordings"] = int(r.coast.sum())
        for count in counts:
            keep = ~(np.isin(r.person, ranked[:count]) & r.coast)
            out[f"without the {count} most recorded"] = by_archive(r, self.values, r.coast, r.east, keep)
        return out

    def without_the_roughest(self, shares=(0.1, 0.25)):
        """The coast's roughest people removed outright: a gap that needs them would close."""
        r, out = self.rows, {}
        people, means, _ = self._person_means(r.coast)
        order = np.argsort(means)
        for share in shares:
            gone = people[order[: int(round(share * len(people)))]]
            keep = ~(np.isin(r.person, gone) & r.coast)
            out[f"without the roughest {int(share * 100)}% of coast people"] = by_archive(
                r, self.values, r.coast, r.east, keep
            )
        return out

    def medians(self):
        r, out = self.rows, {}
        for archive in ARCHIVES + ("both",):
            use = np.ones(len(r), bool) if archive == "both" else r.archive == archive
            _, coast, _ = self._person_means(use & r.coast)
            _, east, _ = self._person_means(use & r.east)
            _, west, _ = self._person_means(use & r.west)
            out[archive] = {
                "coast_median_minus_east_median": round(float(np.median(coast) - np.median(east)), 3),
                "coast_median_minus_west_median": round(float(np.median(coast) - np.median(west)), 3),
                "share_of_coast_people_below_the_east_median": round(float((coast < np.median(east)).mean()), 3),
                "share_of_coast_people_below_the_east_lower_quartile": round(
                    float((coast < np.percentile(east, 25)).mean()), 3
                ),
            }
        return out

    def leave_one_out(self, labels, fewest=1):
        """The coast against the East with each coast hexagon or city left out in turn."""
        r = self.rows
        names = [n for n, c in Counter(labels[r.coast]).items() if c >= fewest]
        gaps = {}
        for name in names:
            keep = ~(r.coast & (labels == name))
            gaps[name] = {
                a: self._gap(keep & (np.ones(len(r), bool) if a == "both" else r.archive == a))
                for a in ARCHIVES + ("both",)
            }
        return {
            "left_out_in_turn": len(names),
            **{
                a: {
                    "weakest_gap": round(max(g[a] for g in gaps.values()), 3),
                    "strongest_gap": round(min(g[a] for g in gaps.values()), 3),
                }
                for a in ARCHIVES + ("both",)
            },
        }

    def _gap(self, keep):
        r = self.rows
        _, coast, _ = self._person_means(keep & r.coast)
        _, east, _ = self._person_means(keep & r.east)
        return float(coast.mean() - east.mean())

    def each_place(self, labels, fewest=5):
        """Each coast hexagon or city on its own against the East."""
        r, out = self.rows, {}
        for name, _ in Counter(labels[r.coast]).most_common():
            here = r.coast & (labels == name)
            people = len(set(r.person[here]))
            if people < fewest:
                continue
            found = PersonGap(r.person, self.values, here, r.east, 1000).report()
            out[name] = found | {
                "lat": round(float(r.lat[here].mean()), 2),
                "lng": round(float(r.lng[here].mean()), 2),
                "people_by_archive": {a: len(set(r.person[here & (r.archive == a)])) for a in ARCHIVES},
            }
        rougher = sum(v["gap"] < 0 for v in out.values())
        return {"places": out, "rougher_than_the_east": rougher, "of": len(out)}


def main():
    rows = AuditRows()
    study = Carriers(rows)
    found = {
        "without_the_most_recorded": study.without_the_most_recorded(),
        "without_the_roughest": study.without_the_roughest(),
        "medians": study.medians(),
        "leave_one_hexagon_out": study.leave_one_out(study.cell),
        "leave_one_city_out": study.leave_one_out(study.city),
        "each_hexagon": study.each_place(study.cell),
        "each_city": study.each_place(study.city, fewest=8),
    }
    (HERE / "audit0345_carriers.json").write_text(json.dumps(found, indent=1) + "\n")
    for section in ("without_the_most_recorded", "without_the_roughest"):
        print("##", section)
        for name, gap in found[section].items():
            show(name, gap) if isinstance(gap, dict) else print(" ", name, gap)
    for section in ("medians", "leave_one_hexagon_out", "leave_one_city_out"):
        print("##", section, json.dumps(found[section]))
    for section in ("each_hexagon", "each_city"):
        print("##", section, found[section]["rougher_than_the_east"], "of", found[section]["of"], "rougher")
        for name, v in found[section]["places"].items():
            print(f"  {name} ({v['lat']}, {v['lng']}) {v['people_by_archive']}: {v['gap']:+.2f} ({v['low']:+.2f} to {v['high']:+.2f})")


if __name__ == "__main__":
    main()
