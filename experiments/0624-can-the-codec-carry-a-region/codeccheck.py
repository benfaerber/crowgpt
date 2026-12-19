"""Made-up sounds and made-up fingerprints: does the gate see a codec that keeps the region, and one that does not?"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from throughcodec import SR, VERSIONS, Sample, Treatments  # isort: skip

from gatereading import Reading, Verdict


class Caw:
    """A made-up call: a falling stack of harmonics in a burst, with a little hiss, in a second and a half."""

    def __init__(self, seed=0):
        rng = np.random.default_rng(seed)
        t = np.arange(int(1.5 * SR)) / SR
        pitch = 620 - 80 * t
        phase = 2 * np.pi * np.cumsum(pitch) / SR
        burst = np.exp(-0.5 * ((t - 0.75) / 0.12) ** 2)
        self.y = burst * sum(np.sin(k * phase) / k for k in range(1, 7)) * 0.3 + 0.003 * rng.standard_normal(len(t))
        self.rng = rng


class Lag:
    """How far, in milliseconds, one sound sits from another, and how alike they are once lined up."""

    REACH = int(0.02 * SR)

    def __init__(self, a, b):
        a, b = a - a.mean(), b - b.mean()
        shifts = range(-self.REACH, self.REACH + 1)
        scores = [float(np.dot(a[self.REACH : -self.REACH], np.roll(b, s)[self.REACH : -self.REACH])) for s in shifts]
        best = int(np.argmax(scores))
        self.ms = 1000 * shifts[best] / SR
        self.alike = scores[best] / float(np.linalg.norm(a[self.REACH : -self.REACH]) * np.linalg.norm(b[self.REACH : -self.REACH]))


class MadeUp:
    """Recordists on two sides whose fingerprints differ along a few directions, and versions that keep or lose them."""

    def __init__(self, people=240, seed=1):
        rng = np.random.default_rng(seed)
        side = rng.integers(0, 2, people)
        rows = rng.integers(1, 4, people)
        self.person = np.repeat(np.arange(people), rows)
        self.label = np.repeat(side, rows)
        signal = np.zeros((2, 1024))
        signal[0, :6], signal[1, :6] = 0.9, -0.9
        voice = np.repeat(rng.normal(0, 0.5, (people, 1024)), rows, 0)
        self.stored = signal[self.label] + voice + rng.normal(0, 1.0, (len(self.label), 1024))
        self.rows = rng.random(len(self.label)) < 0.7
        kept = self.stored + rng.normal(0, 0.2, self.stored.shape)
        erased = kept.copy()
        erased[:, :6] = rng.normal(0, 1.0, (len(self.label), 6))
        self.versions = {name: np.where(self.rows[:, None], self.stored, np.nan) for name in VERSIONS}
        self.versions["codec"] = np.where(self.rows[:, None], kept, np.nan)
        self.versions["envelope"] = np.where(self.rows[:, None], erased, np.nan)

    def reading(self, codec=None):
        versions = dict(self.versions)
        if codec is not None:
            versions["codec"] = versions[codec]
        return Reading(self.person, self.label, ("West", "East"), self.stored, versions, self.rows)


class Checks:
    def __init__(self):
        self.passed, self.failed = [], []

    def expect(self, name, ok, detail=""):
        (self.passed if ok else self.failed).append(name)
        print(("ok   " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))

    def sounds(self):
        caw = Caw()
        made = Treatments().of(caw.y, caw.rng)
        self.expect("six versions, each as long as the sound", set(made) == set(VERSIONS) and all(len(v) == len(caw.y) for v in made.values()))
        self.expect("again is the sound itself", np.array_equal(made["again"], caw.y))
        resampled = Lag(caw.y, made["resampled"])
        self.expect("resampling moves nothing", resampled.ms == 0 and resampled.alike > 0.999, f"{resampled.ms} ms, {resampled.alike:.4f}")
        for name in ("codec", "frozen", "five"):
            lag = Lag(caw.y, made[name])
            self.expect(f"{name} comes back in place and still the call", abs(lag.ms) <= 1.0 and lag.alike > 0.6, f"{lag.ms} ms, {lag.alike:.3f}")
        noise = Lag(caw.y, made["envelope"])
        level = Treatments.envelope
        loud = np.corrcoef(np.abs(level(caw.y, np.random.default_rng(1))), np.abs(made["envelope"]))[0, 1]
        self.expect("envelope keeps the loudness and none of the wave", abs(noise.alike) < 0.1 and loud > 0.3, f"alike {noise.alike:.3f}, loudness {loud:.2f}")

    def sample(self):
        side = np.array(["West"] * 30 + ["East"] * 200 + ["Pacific Northwest"] * 20)
        first, second = Sample(side, drawn=50), Sample(side, drawn=50)
        kept = side[first.rows]
        self.expect("every row that is not East, and the drawn number of East", (kept != "East").sum() == 50 and (kept == "East").sum() == 50)
        self.expect("the same draw twice", np.array_equal(first.rows, second.rows))

    def reading(self):
        made = MadeUp()
        kept = made.reading().report()
        verdict = Verdict(kept)
        right = kept["right"]
        self.expect("a version that keeps the signal scores like the stored one", abs(right["codec"][0] - right["again"][0]) < 0.05, f"{right['again'][0]} and {right['codec'][0]}")
        self.expect("a version that loses it falls to a coin", right["envelope"][0] < 0.6, f"{right['envelope'][0]}")
        self.expect("rows outside the sample are not scored", kept["rows"] == int(made.rows.sum()))
        self.expect("the verdict on a codec that keeps it is carried", verdict.read() == "carried", str(verdict.report()))
        erased = Verdict(made.reading(codec="envelope").report())
        self.expect("the verdict on a codec that loses it is erased", erased.read() == "erased", str(erased.report()))

    def bars(self):
        def told(stored, again, envelope, codec, loss, high):
            return Verdict(
                {
                    "right": {"stored": [stored], "again": [again], "envelope": [envelope], "codec": [codec]},
                    "lost_against_again": {"codec": [loss, 0.0, high]},
                }
            ).read()

        self.expect("bars: carried", told(0.84, 0.84, 0.55, 0.81, 0.03, 0.06) == "carried")
        self.expect("bars: partly when the loss is large", told(0.84, 0.84, 0.55, 0.72, 0.12, 0.16) == "partly")
        self.expect("bars: partly when the loss might be ten points", told(0.84, 0.84, 0.55, 0.80, 0.04, 0.11) == "partly")
        self.expect("bars: erased", told(0.84, 0.84, 0.55, 0.57, 0.27, 0.31) == "erased")
        self.expect("bars: no reading when again is not the stored", told(0.84, 0.80, 0.55, 0.81, 0.0, 0.02) == "the check did not work")
        self.expect("bars: no reading when shaped noise still tells", told(0.84, 0.84, 0.70, 0.81, 0.03, 0.06) == "the check did not work")


def main():
    checks = Checks()
    checks.sounds()
    checks.sample()
    checks.reading()
    checks.bars()
    print(f"{len(checks.passed)} passed, {len(checks.failed)} failed")
    sys.exit(1 if checks.failed else 0)


if __name__ == "__main__":
    main()
