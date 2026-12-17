"""Blind sheets for the audit: one side of 24 kept bouts and 24 bouts with no named songbird, shuffled, counted notes marked.

    pipelines/representation/.venv-birdnet/bin/python experiments/0322-do-other-birds-go-quiet/audit_sheets.py

Writes audit_blind_<n>.png and audit_blind_key.json beside the cached moments. Read the sheets before the key.
"""

import json

import joblib
import matplotlib
import numpy as np
from activity import Names, Rules
from caws import FREQ, Sound
from corpus import OUT, SR, Corpus
from moments import GUARD_S, Moment, SongBand
from scan import Scanner
from scipy.signal import find_peaks

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

EACH, PER_SHEET = 24, 12


class BlindSheets:
    def __init__(self):
        self.corpus, self.rules, self.rng = Corpus(), Rules(Names()), np.random.default_rng(77)
        bouts = [m for m in joblib.load(OUT / "moments_test.joblib") if m.kind == "bout"]
        kept = [("kept", m) for m in self.one_each([m for m in bouts if self.rules.refusal(m) is None])]
        songless = [("songless", m) for m in self.one_each([m for m in bouts if self.songless(m)])]
        both = kept + songless
        self.items = [both[i] + (self.rng.choice(["before", "after"]),) for i in self.rng.permutation(len(both))]

    def songless(self, moment: Moment) -> bool:
        return (self.rules.refusal(moment) == "no songbird"
                and not any(moment.windows[s, k]["songbirds"] for s in ("before", "after") for k in (0, 1, 2)))

    def one_each(self, moments: list[Moment]) -> list[Moment]:
        people: dict[str, Moment] = {}
        for i in self.rng.permutation(len(moments)):
            people.setdefault(moments[i].who, moments[i])
        return list(people.values())[:EACH]

    def panel(self, axis, number: int, moment: Moment, side: str) -> int:
        start = moment.on - GUARD_S - 6 if side == "before" else moment.off + GUARD_S
        sound = Sound(Scanner.decode(self.corpus.recordings.path(moment.rid)), start, start + 6, margin=0.5)
        rows = slice(sound.frame(start), sound.frame(start + 6))
        envelope = SongBand(sound).envelope[rows]
        peaks, _ = find_peaks(envelope, height=np.percentile(envelope, 10) + SongBand.OVER_DB,
                              prominence=SongBand.PROMINENCE_DB, distance=SongBand.SPACING)
        image = 10 * np.log10(sound.power[rows][:, (FREQ >= 300) & (FREQ <= 10500)].T + 1e-9)
        low, high = np.percentile(image, [30, 99.7])
        axis.imshow(image, origin="lower", aspect="auto", cmap="magma", vmin=low, vmax=high, extent=(0, 6, 0.3, 10.5))
        axis.plot(peaks / 100, np.full(len(peaks), 10.1), "v", color="cyan", ms=9)
        axis.axhline(2.5, color="w", lw=0.6, ls=":")
        axis.set_title(f"#{number}  {len(peaks)} notes", fontsize=15)
        return len(peaks)

    def draw(self):
        key = []
        for sheet in range(0, len(self.items), PER_SHEET):
            figure, axes = plt.subplots(4, 3, figsize=(24, 20))
            for axis, (label, moment, side) in zip(axes.flat, self.items[sheet:sheet + PER_SHEET]):
                key.append([label, moment.rid, side, self.panel(axis, len(key), moment, side)])
            figure.tight_layout()
            figure.savefig(OUT / f"audit_blind_{sheet // PER_SHEET}.png", dpi=62)
            plt.close(figure)
        (OUT / "audit_blind_key.json").write_text(json.dumps(key))


if __name__ == "__main__":
    BlindSheets().draw()
