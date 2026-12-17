"""The one look at raptor events: primary, secondaries and controls."""

import json
from collections import Counter

import numpy as np
from measure import Estimator
from run import HERE, MEASURED, NULL_BAND, MatchedTest, Overlays, Table, arrays, holm

SECONDARY = ("duration", "interval", "peak_hz", "harshness", "loudness", "crowd_change")
MIN_PEOPLE = 30
BIN_S = 3.0


class Outcome:
    def __init__(self):
        chosen = json.loads((HERE / "settings.json").read_text())["chosen"].split("|")
        self.estimator = Estimator(chosen[0], chosen[1], float(chosen[2]))
        self.review = {int(k): v for k, v in json.loads((HERE / "review.json").read_text())["raptor"].items()}
        self.placebos = Table("placebo", self.estimator).rows
        self.raptors = Table("raptor", self.estimator, keep=lambda e: self.answer(e) != "no").rows

    def answer(self, row: dict) -> str:
        return self.review.get(row["id"], "no")

    def primary_rows(self, unsure: bool = False, jays: bool = False) -> list[dict]:
        answers = ("yes", "unsure") if unsure else ("yes",)
        return [r for r in self.raptors if self.answer(r) in answers and (jays or not r["jay"] or "Owl" in r["name"])]

    def test(self, rows: list[dict], key: str = "change", placebos: list[dict] | None = None) -> dict:
        test = MatchedTest(rows, placebos or self.placebos, key)
        return test.run() if test.sets else {"events": 0, "people": 0, "p": 1.0}

    def corrected(self, primary: dict) -> dict:
        raptor, song = (Overlays(1).artefact(self.estimator, k) for k in ("raptor", "placebo"))
        shift = raptor["whole"]["mean"] - song["whole"]["mean"]
        spread = lambda r: (r[1] - r[0]) / 3.92  # noqa: E731
        error = np.sqrt(spread(primary["interval"]) ** 2 + spread(raptor["whole"]["interval"]) ** 2
                        + spread(song["whole"]["interval"]) ** 2)
        centre = primary["difference"] - shift
        return {"raptor_overlay": raptor, "songbird_overlay": song, "artefact": shift, "difference": centre,
                "interval": [centre - 1.96 * error, centre + 1.96 * error]}

    def verdict(self, primary: dict, corrected: dict) -> str:
        clear = lambda r: r["interval"][0] > 0 or r["interval"][1] < 0  # noqa: E731
        if primary["p"] < 0.05 and clear(primary) and clear(corrected) and primary["people"] >= MIN_PEOPLE:
            return "passes"
        inside = max(map(abs, primary["interval"])) < NULL_BAND
        return "null" if inside else "underpowered"

    def honest_p(self, size: int, rounds: int = 200) -> dict:
        rng = np.random.default_rng(5)
        values = []
        for k in range(rounds):
            order = rng.permutation(len(self.placebos))
            fake = [self.placebos[i] for i in order[:size]]
            rest = [self.placebos[i] for i in order[size:]]
            values.append(MatchedTest(fake, rest, "change", seed=k).run()["p"])
        return {"rounds": rounds, "share_below_0.05": float(np.mean(np.array(values) < 0.05))}

    def course(self, rows: list[dict]) -> dict:
        """Caws per second in 3 s bins around the onset, averaged over people."""
        edges = np.arange(-15, 15 + BIN_S, BIN_S)
        people = {}
        for row in rows:
            heard = arrays(row["heard"])
            caws = heard[self.estimator.events][self.estimator.crow(heard[self.estimator.events])][:, 2]
            onset, side = row["onset"], row["side"]
            rate = np.full(len(edges) - 1, np.nan)
            for i, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
                shift = 1.5 if a >= 0 else 0.0
                if max(abs(a), abs(b)) <= side:
                    rate[i] = ((caws >= onset + a + shift) & (caws < onset + b + shift)).sum() / BIN_S
            people.setdefault(row["who"], []).append(rate)
        table = np.array([np.nanmean(v, axis=0) if len(v) > 1 else v[0] for v in people.values()])
        return {"bin_start_s": edges[:-1].tolist(), "caws_per_s": np.nanmean(table, axis=0).round(4).tolist(),
                "people": np.isfinite(table).sum(0).tolist()}

    def report(self) -> dict:
        rows = self.primary_rows()
        primary = self.test(rows)
        corrected = self.corrected(primary)
        secondary = {k: self.test(rows, k) for k in SECONDARY}
        holm(secondary)
        american = [r for r in rows if r["slug"] == "american-crow"]
        other = [r for r in rows if r["slug"] != "american-crow"]
        owls = [r for r in rows if "Owl" in r["name"]]
        return {
            "estimator": self.estimator.name, "verdict": self.verdict(primary, corrected),
            "raptor_species": dict(Counter(r["name"] for r in rows).most_common()),
            "crow_species": dict(Counter(r["slug"] for r in rows).most_common()),
            "placebo_species": dict(Counter(r["name"] for r in self.placebos).most_common(20)),
            "placebo_events": len(self.placebos), "placebo_people": len({r["who"] for r in self.placebos}),
            "primary": primary, "corrected_for_overlay_artefact": corrected, "secondary": secondary,
            "controls": {
                "background_change_db": self.test(rows, "background_change"),
                "crow_window_share_change": self.test(rows, "share_change"),
                "american_crow_only": self.test(american), "other_corvus_only": self.test(other),
                "confidence_0.7": self.test([r for r in rows if r["confidence"] >= 0.7]),
                "with_unsure": self.test(self.primary_rows(unsure=True)),
                "with_jays": self.test(self.primary_rows(jays=True)),
                "placebo_as_raptor": self.honest_p(len(rows))},
            "exploratory": {"owls": self.test(owls), "hawks_eagles_falcons": self.test([r for r in rows if r not in owls])},
            "course": {"raptor": self.course(rows), "placebo": self.course(self.placebos)},
        }


def main():
    report = Outcome().report()
    (HERE / "results.json").write_text(json.dumps(report, indent=1))
    (MEASURED / "done.txt").write_text("raptor events scored\n")
    print(json.dumps({k: report[k] for k in ("verdict", "primary", "corrected_for_overlay_artefact", "secondary", "controls")}, indent=1))
