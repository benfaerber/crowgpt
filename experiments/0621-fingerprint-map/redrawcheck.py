"""The split-half map test on made-up hexagons, where what was planted is known."""

import numpy as np

from redraw import Frame, Halves, Redraw, Sheet


class MadeUp:
    """A patch of hexagons, a dozen or so voices in each, every voice its own recordist."""

    def __init__(self, seed=1, wide=14, tall=10, width=6):
        self.rng = np.random.default_rng(seed)
        cells = np.array([(q, r) for q in range(wide) for r in range(tall)])
        cell = np.repeat(np.arange(len(cells)), self.rng.integers(8, 24, len(cells)))
        self.sheet = Sheet(np.arange(len(cell)), cell, cells, (cells[:, 0] >= wide // 2).astype(int))
        self.width = width
        x, y = cells[:, 0] + cells[:, 1] / 2, cells[:, 1]
        self.region = np.sin(x / 3) + np.cos(y / 2.5)
        self.flock = self.rng.normal(0, 1, len(cells))
        self.sides = np.where(self.sheet.side == 1, 2.0, -2.0)

    def noise(self):
        return self.rng.normal(0, 1, (len(self.sheet.cell), self.width))

    def voices(self, field, along=2):
        out = self.noise()
        out[:, along] += field[self.sheet.cell]
        return out

    def redraw(self, values, by_side=False, **twins):
        frame = Frame("made up", self.sheet, by_side=by_side)
        drawn = Redraw(self.sheet, Halves(len(self.sheet.cell), splits=30)).of(frame, values, **twins)
        return {kind: round(float(drawn.value(kind)[0]), 2) for kind in drawn.against}


def checks():
    made = MadeUp()
    found = made.redraw(made.noise())
    yield f"nothing planted: no agreement ({found['agreement']}), none among neighbours ({found['neighbours']})", abs(found["agreement"]) < 0.15 and abs(found["neighbours"]) < 0.15

    found = made.redraw(made.voices(made.region))
    yield f"a region planted in one of six numbers: found ({found['agreement']}) and neighbours agree ({found['neighbours']})", found["agreement"] > 0.7 and found["neighbours"] > 0.4

    found = made.redraw(made.voices(made.flock))
    yield f"a flock in each hexagon: repeats ({found['agreement']}) but neighbours do not ({found['neighbours']})", found["agreement"] > 0.7 and abs(found["neighbours"]) < 0.2

    found = made.redraw(made.voices(made.sides), by_side=True)
    yield f"two sides and nothing else, sides taken off: nothing left ({found['agreement']})", abs(found["agreement"]) < 0.15

    found = made.redraw(made.voices(made.sides + made.region), by_side=True)
    yield f"two sides and a region, sides taken off: the region is left ({found['agreement']})", found["agreement"] > 0.6

    voices = made.voices(made.region)
    found = made.redraw(voices, added=made.noise(), carried=made.voices(made.region))
    yield f"twins that carry the voice: background adds nothing ({found['background_added']}), donors redraw the map ({found['twins_at_donor']})", abs(found["background_added"]) < 0.15 and found["twins_at_donor"] > 0.7

    found = made.redraw(voices, added=made.voices(made.region), carried=made.noise())
    yield f"twins that carry the place: the background redraws the map ({found['background_added']}), donors do not ({found['twins_at_donor']})", found["background_added"] > 0.7 and abs(found["twins_at_donor"]) < 0.15

    halves = Halves(len(made.sheet.cell), splits=30)
    for by_side, where in ((False, "anywhere"), (True, "within their side, sides taken off")):
        frame = Frame("dealt", made.sheet, by_side=by_side)
        dealt = Redraw(made.sheet.dealt(made.rng, frame.dealing), halves).of(frame, voices)
        value = round(float(dealt.value("agreement")[0]), 2)
        yield f"the region's voices dealt among hexagons {where}: gone ({value})", abs(value) < 0.15


if __name__ == "__main__":
    failed = [name for name, passed in checks() if print("ok  " if passed else "FAIL", name) or not passed]
    raise SystemExit(1 if failed else 0)
