"""Lay calls of known length into crow-free background and see what the cutter reports.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python -I \
      experiments/0327-fresh-witnesses/detector.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import extract as X  # noqa: E402
import numpy as np  # noqa: E402

from fetch import Audio  # noqa: E402
from labels import Sample  # noqa: E402
from witnesses import HERE  # noqa: E402

HEIGHTS = range(0, 27, 3)
PAIRS = 200


class Bench:
    def __init__(self, seed=327):
        self.rng = np.random.default_rng(seed)
        self.ear = X.Ear()
        rows = Sample("corpus").eligible(Sample("fresh").people())
        self.rows = [rows[i] for i in self.rng.permutation(len(rows))]

    def calls(self, wanted=40):
        """The clearest call from recordings whose calls stand at least 25 dB up."""
        found = []
        for row in self.rows:
            path = X.ITEMS / f"{X.key(row)}.npz"
            if not path.exists():
                continue
            item = np.load(path)
            if "error" in item or item["height"].max() < 25:
                continue
            best = int(item["height"].argmax())
            on, off = item["calls"][best]
            sound = X.Recording(self.ear, Audio.path(row)).low
            cut = sound[int((on - 0.05) * X.SR_LOW):int((off + 0.05) * X.SR_LOW)]
            found.append((cut, off - on, float(item["width"][best])))
            if len(found) == wanted:
                return found
        return found

    def backgrounds(self, wanted=40):
        found = []
        for row in self.rows:
            recording = X.Recording(self.ear, Audio.path(row))
            for (on, off), _, crow, _ in recording.windows():
                if crow < 0.03 and off - on == 3:
                    found.append(recording.low[int(on * X.SR_LOW):int(off * X.SR_LOW)])
                    break
            if len(found) == wanted:
                return found
        return found

    def trial(self, call, length, width, ground, height):
        envelope = X.Envelope(ground)
        loud = X.Envelope(np.pad(call, X.SR_LOW // 4)).level.max()
        mixed = ground.copy()
        at = int(1.2 * X.SR_LOW)
        gain = envelope.floor * 10 ** (height / 20) / loud
        mixed[at:at + len(call)] += call * gain
        on, off = 1.2 + 0.05, 1.2 + 0.05 + length
        hits = [c for c in X.prior.exp103.segment_caws_in_windows(mixed, X.SR_LOW, [(0.0, 3.0)], 40)
                if min(c["offset"], off) - max(c["onset"], on) > 0.5 * length]
        if not hits:
            return None
        hit = max(hits, key=lambda c: min(c["offset"], off) - max(c["onset"], on))
        measured = X.prior.compute_caw_fwhm(mixed, X.SR_LOW, hit["onset"], hit["offset"])
        return hit["dur"] - length, measured - width

    def run(self):
        calls, grounds = self.calls(), self.backgrounds()
        pairs = [(self.rng.integers(len(calls)), self.rng.integers(len(grounds))) for _ in range(PAIRS)]
        table = []
        for height in HEIGHTS:
            got = [self.trial(*calls[c], grounds[g], height) for c, g in pairs]
            kept = np.array([g for g in got if g]) * 1000
            table.append({
                "peak_above_floor_db": height, "found": round(len(kept) / len(got), 3),
                "duration_error_ms": round(float(np.median(kept[:, 0])), 1) if len(kept) else None,
                "width_error_ms": round(float(np.median(kept[:, 1])), 1) if len(kept) else None})
        return {"calls": len(calls), "backgrounds": len(grounds), "pairs": PAIRS, "levels": table}


if __name__ == "__main__":
    result = Bench().run()
    (HERE / "detector.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))
