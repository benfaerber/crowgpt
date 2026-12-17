"""Cut short playable clips from the excerpts 0326 saved."""

import base64
import io
import sqlite3

import numpy as np
import places  # noqa: F401
import soundfile as sf
from calls import FPS, HOP, SR, CallFinder
from catalogue import DATA
from measure import Excerpt, extracted, load

LEAD, TAIL, LONGEST = 0.12, 0.25, 2.8
LOUDNESS, CEILING = 0.16, 0.95


class Voices:
    def __init__(self):
        self.finder = CallFinder()
        self.peaks = {i: r["peaks"] for i, r in extracted().items() if r["refused"] is None}
        db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        self.numbers = dict(
            db.execute("select id, source_ref from recordings where slug = 'american-crow'")
        )
        db.close()
        self.made = {}

    def clip(self, row):
        if row.id not in self.made:
            self.made[row.id] = {
                "when": row.day.strftime("%B %Y"),
                "number": f"ML{self.numbers[row.id]}" if row.archive == "A" else None,
                "audio": self._audio(row.id),
            }
        return self.made[row.id]

    def _audio(self, rid):
        excerpt = Excerpt(load(rid, "calls"), self.peaks[rid], self.finder)
        first = max(excerpt.calls, key=lambda c: c.snr)
        ends = [c.stop for c in excerpt.calls if 0 <= c.stop - first.start <= LONGEST * FPS]
        a = max(0, first.start * HOP - int(LEAD * SR))
        piece = excerpt.y[a : max(ends) * HOP + int(TAIL * SR)].copy()
        loud = excerpt.y[first.start * HOP : first.stop * HOP]
        gain = LOUDNESS / (np.sqrt(np.mean(loud**2)) + 1e-9)
        piece *= min(gain, CEILING / (np.abs(piece).max() + 1e-9))
        fade = np.linspace(0, 1, SR // 50)
        piece[: len(fade)] *= fade
        piece[-len(fade) :] *= fade[::-1]
        out = io.BytesIO()
        sf.write(out, piece, SR, format="MP3")
        return base64.b64encode(out.getvalue()).decode()
