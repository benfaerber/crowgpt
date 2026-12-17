"""Questions asked after the held-out half was scored. Nothing here is a test."""

import json

import numpy as np
from calls import NAMES
from catalogue import HERE
from drift import HeadScores, region
from run import ARCHIVE_PAIRS, FAR, NEAR, OCEAN, PITCH, REGION, Study
from similarity import Contrast, Judge

WEST = ("California", "Interior West")
EAST = ("Midwest", "Northeast", "South")
UTAH = (36.99, 42.01, -114.06, -109.04)
WINTER = (11, 12, 1, 2)


class Explorer:
    def __init__(self, study):
        self.study = study
        self.nodes, self.table = study.nodes, study.table
        self.values = self.nodes.average(study.clean)
        self.node_region = np.array(
            [region(a, b) for a, b in zip(self.nodes.lat, self.nodes.lng)]
        )
        self.region = np.array([region(a, b) for a, b in zip(self.table.lat, self.table.lng)])

    def one_place_removed(self):
        """The near contrast with each wide block of the map left out in turn."""
        main = self.study.main
        per = main.per_anchor(self.values).mean(1)
        out = {
            str(b): round(float(per[main.wide_block != b].mean()), 4)
            for b in np.unique(main.wide_block)
        }
        return {"lowest": min(out.items(), key=lambda kv: kv[1]), "highest": max(out.values())}

    def inside_one_side(self):
        out = {}
        for name, keep in {
            "east_of_102": np.isin(self.node_region, EAST),
            "west_without_pacific_northwest": np.isin(self.node_region, WEST),
            "pacific_northwest": self.node_region == "Pacific Northwest",
        }.items():
            contrast = Contrast(self.nodes, NEAR, FAR, keep=keep)
            if len(contrast.anchors) >= 20:
                out[name] = Judge(contrast).verdict(self.values)
        return out

    def after_region_means(self):
        """Take away each region's average, then ask again."""
        values = self.values.copy()
        for name in np.unique(self.node_region):
            mine = self.node_region == name
            values[mine] -= values[mine].mean(0)
        return {
            "near_minus_far": Judge(self.study.main).verdict(values),
            "region_minus_continent": Judge(
                Contrast(self.nodes, REGION, OCEAN), wide=True
            ).verdict(values),
        }

    def person_means(self, column, keep):
        t = self.table
        keep = keep & ~np.isnan(column)
        return {p: column[keep & (t.person == p)].mean() for p in np.unique(t.person[keep])}

    def west_against_east(self):
        t = self.table
        raw = t.measures()
        clean = t.without_conditions(raw)
        rng = np.random.default_rng(17)
        out = {}
        for archive in ARCHIVE_PAIRS:
            if archive == "across":
                continue
            mine = t.archive == archive
            out[archive] = {}
            for k, name in enumerate(NAMES):
                west, east = (
                    np.array(
                        list(
                            self.person_means(
                                clean[:, k], mine & np.isin(self.region, side)
                            ).values()
                        )
                    )
                    for side in (WEST, EAST)
                )
                boot = [
                    rng.choice(west, len(west)).mean() - rng.choice(east, len(east)).mean()
                    for _ in range(2000)
                ]
                low, high = np.percentile(boot, [2.5, 97.5])
                out[archive][name] = {
                    "west_minus_east": round(float(west.mean() - east.mean()), 3),
                    "low": round(float(low), 3),
                    "high": round(float(high), 3),
                    "in_sd_between_people": round(
                        float((west.mean() - east.mean()) / np.r_[west, east].std()), 3
                    ),
                    "people": [len(west), len(east)],
                }
        return out

    def utah(self):
        t = self.table
        low, high, left, right = UTAH
        here = (t.lat > low) & (t.lat < high) & (t.lng > left) & (t.lng < right)
        pitch = t.measures()[:, PITCH]
        clean = t.without_conditions(pitch[:, None])[:, 0] + np.nanmean(pitch)
        means = np.array(list(self.person_means(clean, here).values()))
        if not len(means):
            return {"people": 0}
        return {
            "people": len(means),
            "recordings": int(here.sum()),
            "hz": round(float(440 * 2 ** (means.mean() / 12)), 1),
            "semitones": round(float(means.mean()), 2),
            "standard_error": round(float(means.std() / np.sqrt(len(means))), 2),
        }

    def winter_heads(self):
        """How often each head fires by region when no crow is being fed."""
        t = self.table
        ids = [r.id for r in t.rows]
        scores = HeadScores(ids)
        chance = 1 / (1 + np.exp(-scores.matrix(ids, "crow")))
        winter = np.array([r.day.month in WINTER for r in t.rows])
        out = {}
        for season, keep in {"november_to_february": winter, "other_months": ~winter}.items():
            out[season] = {}
            for name in np.unique(self.region):
                mine = keep & (self.region == name) & ~np.isnan(chance[:, 0])
                out[season][str(name)] = {"recordings": int(mine.sum())} | {
                    "people": len(np.unique(t.person[mine]))
                }
                for k, head in enumerate(scores.classes):
                    fires = self.person_means((chance[:, k] > 0.5).astype(float), mine)
                    out[season][str(name)][head] = round(float(np.mean(list(fires.values()))), 3)
        return out


def main():
    out = {}
    for half in ("development", "held-out"):
        e = Explorer(Study(half))
        out[half] = {
            "one_place_removed": e.one_place_removed(),
            "inside_one_side": e.inside_one_side(),
            "after_region_means": e.after_region_means(),
            "west_against_east": e.west_against_east(),
            "utah": e.utah(),
            "heads_by_season": e.winter_heads(),
        }
    (HERE / "exploratory.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
