"""Exploratory checks after the planned test: what simpler counters would have claimed.

    ... extra.py        writes exploratory.json
"""

import json
import sqlite3

import numpy as np
from measure import Estimator
from outcome import Outcome
from overlay import Mixer
from run import HERE, MatchedTest, Table
from scan import DATA_DIR, OUT, SR, Scanner

RAPTOR_WORDS = ("hawk", "owl", "eagle", "falcon", "raptor", "buzzard", "kite", "mob", "goshawk", "kestrel", "merlin", "osprey")


class CrowWindows:
    """BirdNET's crow share after a newcomer is mixed in, against the same audio without it."""

    def __init__(self):
        Mixer.start()
        self.mixes = [m for m in json.loads((OUT / "overlay" / "mix_1.json").read_text()) if m["outcome"] == "ok"]

    def share(self, audio: np.ndarray, start: float, side: float) -> float:
        crow = []
        for t in np.arange(start, start + side - 3 + 1e-6, 1.5):
            scores, _ = Mixer.listener.net(audio[int(t * SR):int((t + 3) * SR)])
            crow.append(scores[Mixer.listener.species.corvus].max() >= 0.25)
        return float(np.mean(crow))

    def shift(self, mix: dict) -> float:
        rng = np.random.default_rng(mix["seed"])
        clean = Scanner.decode(mix["path"]).copy()
        at = rng.uniform(10.0, len(clean) / SR - 14.5)
        calls = Mixer.calls[mix["kind"]][rng.integers(len(Mixer.calls[mix["kind"]]))]
        assert abs(at - mix["inserted"]) < 1e-6 and calls.species == mix["species"]
        track = calls.track(rng)
        scale = Mixer.level(clean, at) - Mixer.peak(track) + mix["level"]
        mixed, a = clean.copy(), int(at * SR)
        n = min(len(track), len(clean) - a)
        mixed[a:a + n] += track[:n] * 10 ** (scale / 20)
        start = mix["onset"] + 1.5
        return self.share(mixed, start, mix["side"]) - self.share(clean, start, mix["side"])

    def report(self) -> dict:
        out, rng = {}, np.random.default_rng(0)
        for kind in ("raptor", "placebo"):
            shifts = np.array([self.shift(m) for m in self.mixes if m["kind"] == kind])
            boot = shifts[rng.integers(len(shifts), size=(5000, len(shifts)))].mean(1)
            out[kind] = {"mixtures": len(shifts), "mean": float(shifts.mean()), "interval": np.percentile(boot, [2.5, 97.5]).tolist()}
        return out


def losses(outcome: Outcome) -> dict:
    kept = {r["id"] for r in outcome.primary_rows()}
    raw = [e for e in json.loads((OUT / "measured" / "raptor.json").read_text())
           if outcome.answer(e) == "yes" and (not e["jay"] or "Owl" in e["name"])]
    few = covered = 0
    for e in raw:
        if e["id"] in kept:
            continue
        heard = {b: np.array(r).reshape(-1, 9) for b, r in e["heard"].items()}
        before = (e["onset"] - e["side"], e["onset"])
        if len(outcome.estimator.caws(heard, before)) < 2:
            few += 1
        else:
            covered += 1
    return {"reviewed_yes_without_jays": len(raw), "fewer_than_two_caws_before": few, "mostly_covered": covered}


def remarks(rows: list[dict]) -> list[bool]:
    db = sqlite3.connect(f"file:{DATA_DIR / 'corvid.db'}?mode=ro", uri=True)
    told = []
    for row in rows:
        raw = json.loads(db.execute("SELECT raw FROM recordings WHERE id = ?", (row["id"],)).fetchone()[0] or "{}")
        text = " ".join(str(raw.get(k) or "") for k in ("mediaNotes", "rmk", "description", "also", "caption")).lower()
        told.append(any(w in text for w in RAPTOR_WORDS))
    return told


def main():
    outcome = Outcome()
    rows = outcome.primary_rows()
    result = {"losses": losses(outcome), "other_counters": {}}
    ids = {r["id"] for r in rows}
    for estimator in Estimator.all():
        raptors = [r for r in Table("raptor", estimator).rows if r["id"] in ids]
        test = MatchedTest(raptors, Table("placebo", estimator).rows, "change").run()
        result["other_counters"][estimator.name] = {k: test[k] for k in ("people", "difference", "interval", "p")}
    told = remarks(rows)
    result["remark_mentions_raptor"] = {
        "yes": outcome.test([r for r, t in zip(rows, told) if t]), "no": outcome.test([r for r, t in zip(rows, told) if not t])}
    busy = np.median([r["caws"] / r["side"] for r in rows])
    result["calling_before"] = {
        "above_median": outcome.test([r for r in rows if r["caws"] / r["side"] > busy]),
        "at_or_below": outcome.test([r for r in rows if r["caws"] / r["side"] <= busy])}
    result["crow_window_share_shift_in_overlays"] = CrowWindows().report()
    (HERE / "exploratory.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
