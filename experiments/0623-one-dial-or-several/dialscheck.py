"""The dials and the distances on made-up recordings where the answer is known."""

import numpy as np
from dials import Between, Contest, Distances

WIDTH = 96
PEOPLE = 1500
REGIONS = ("California", "Interior West", "East")
SHARES = (0.2, 0.2, 0.6)
ALONG = {"California": 1.0, "Interior West": 0.5, "East": 0.0}
DEALS = 8


class MadeUp:
    """Recordists with one to four recordings each, in regions set along one direction of a noisy fingerprint."""

    def __init__(self, seed, own=0.0, dealt=False):
        rng = np.random.default_rng(seed)
        home = rng.choice(len(REGIONS), PEOPLE, p=SHARES)
        rows = np.repeat(np.arange(PEOPLE), rng.integers(1, 5, PEOPLE))
        line, aside = np.linalg.qr(rng.normal(size=(WIDTH, 2)))[0].T
        place = np.array([ALONG[name] for name in REGIONS])[home]
        voice = 3.0 * place[:, None] * line + own * (home == REGIONS.index("Interior West"))[:, None] * aside
        self.x = (voice + rng.normal(size=(PEOPLE, WIDTH)))[rows] + rng.normal(size=(len(rows), WIDTH))
        self.person = rows.astype(str)
        self.label = (rng.permutation(home) if dealt else home)[rows]

    def contest(self):
        return Contest(self.person, self.label, REGIONS).report(self.x)

    def between(self):
        return Between(Distances(self.x, self.person, self.label, REGIONS), "East", "California", "Interior West").report()


class Checks:
    def __init__(self):
        self.failed = 0

    def check(self, what, passed, shown):
        self.failed += not passed
        print(f"{'ok  ' if passed else 'FAIL'} {what}: {shown}")

    def run(self):
        line, own = MadeUp(1), MadeUp(2, own=1.5)
        found = line.contest()
        self.check("one line, a second dial adds nothing", abs(found["two_over_one"][0]) < 0.02, found["two_over_one"])
        where = line.between()
        self.check("one line, the interior is half way along", abs(where["along_the_line"][0] - 0.5) < 0.08, where["along_the_line"])
        low, high = where["off_the_line_squared"][1:]
        self.check("one line, the interior is on it", low < 0 < high or abs(where["off_the_line_squared"][0]) < 0.01, where["off_the_line_squared"])
        found = own.contest()
        self.check("a feature of its own, the second dial finds it", found["two_over_one"][1] > 0.03, found["two_over_one"])
        apart = found["told_from_the_rest"]
        self.check(
            "a feature of its own, the interior is told from the rest better with two dials",
            apart["dials_2"]["Interior West"][0] > apart["dials_1"]["Interior West"][0] + 0.03,
            (apart["dials_1"]["Interior West"], apart["dials_2"]["Interior West"]),
        )
        where = own.between()
        self.check("a feature of its own, the interior is off the line", where["off_the_line_squared"][1] > 0, where["off_the_line_squared"])
        self.check("a feature of its own, still half way along", abs(where["along_the_line"][0] - 0.5) < 0.08, where["along_the_line"])
        dealt = [MadeUp(seed, dealt=True).contest() for seed in range(3, 3 + DEALS)]
        for dials in ("dials_1", "dials_2"):
            mean = float(np.mean([found[dials][0] for found in dealt]))
            self.check(f"labels dealt {DEALS} times, chance with {dials[-1]}", abs(mean - 1 / 3) < 0.012, round(mean, 3))
        return self.failed


if __name__ == "__main__":
    raise SystemExit(Checks().run())
