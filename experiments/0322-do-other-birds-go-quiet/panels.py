"""Contact sheets for checking the instruments by eye: where a bout starts and ends, and whether named songbirds are there.

    ... panels.py development|test

Bouts are drawn with only 1.5 s either side, so the sheets do not show the outcome.
"""

import sys

import joblib
import matplotlib
import numpy as np
from activity import Names, Rules
from caws import FREQ, Sound
from corpus import OUT, SR, Corpus
from moments import CAW, GUARD_S, Moment
from scan import Scanner

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


class Sheet:
    ROWS, COLUMNS = 4, 4

    def __init__(self, corpus: Corpus, rules: Rules):
        self.corpus, self.rules = corpus, rules

    def draw(self, moments: list[Moment], path, reach: float):
        figure, axes = plt.subplots(self.ROWS, self.COLUMNS, figsize=(22, 14))
        for axis, moment in zip(axes.flat, moments):
            self.panel(axis, moment, reach)
        figure.tight_layout()
        figure.savefig(path, dpi=60)
        plt.close(figure)

    def panel(self, axis, moment: Moment, reach: float):
        audio = Scanner.decode(self.corpus.recordings.path(moment.rid))
        t0, t1 = moment.on - reach, min(moment.off + reach, len(audio) / SR)
        sound = Sound(audio, t0, t1, margin=0.0)
        keep = (FREQ >= 300) & (FREQ <= 10000)
        image = 10 * np.log10(sound.power[:, keep].T + 1e-9)
        low, high = np.percentile(image, [20, 99.8])
        axis.imshow(image, origin="lower", aspect="auto", cmap="magma", vmin=low, vmax=high, extent=(t0, t1, 0.3, 10))
        for edge in (moment.on, moment.off):
            axis.axvline(edge, color="cyan", lw=1)
        for start, end, *_, corvus in moment.caws:
            if corvus >= CAW:
                axis.plot([start, end], [0.5, 0.5], color="lime", lw=4)
        axis.set_xlim(t0, t1)
        names = []
        if reach > 5:
            for (_, k), window in moment.windows.items():
                if k in (0, 1, 2) and self.rules.names.best(window) >= 0.1:
                    species, score = max(window["songbirds"].items(), key=lambda x: x[1])
                    names.append((score, self.rules.names.common[species], window["start"]))
        title = ", ".join(sorted({f"{n} {s:.2f}" for s, n, _ in sorted(names, reverse=True)[:2]}))
        axis.set_title(f"{moment.kind} r{moment.rid} {title}", fontsize=10)


def main(half: str):
    corpus, rules, rng = Corpus(), Rules(Names()), np.random.default_rng(1)
    everything = joblib.load(OUT / f"moments_{half}.joblib")
    sheet = Sheet(corpus, rules)
    for kind, reach in (("bout", 1.5), ("free", GUARD_S + 6)):
        mine = [m for m in everything if m.kind == kind and rules.refusal(m) is None]
        one_each = {mine[i].who: mine[i] for i in rng.permutation(len(mine))}
        sheet.draw(list(one_each.values())[:16], OUT / f"panels_{half}_{kind}.png", reach)


if __name__ == "__main__":
    main(sys.argv[1])
