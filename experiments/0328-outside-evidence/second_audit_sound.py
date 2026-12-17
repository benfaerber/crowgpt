"""Raw-audio half of the second audit: are calls, silences and changes of bird really there?

  nice -n 10 crowgpt/.venv/bin/python -I experiments/0328-outside-evidence/second_audit_sound.py
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
import soundfile  # noqa: E402
from scipy.signal import butter, sosfiltfilt  # noqa: E402

from second_audit import REPO, Openings, Sound  # noqa: E402

AUDIO = REPO / "data/research/outside-rook-identity-context/audio"
UNREADABLE = {"20210206_090000"}
SR, STEP = 48000, 2400


class Ears:
    BAND = butter(4, [500, 8000], "bandpass", fs=SR, output="sos")

    def band(self, sheet, start, end):
        sound = soundfile.read(AUDIO / f"{sheet.name}.flac", start=int(start * SR), frames=int((end - start) * SR),
                               dtype="float32", always_2d=True)[0]
        return sosfiltfilt(self.BAND, sound, axis=0)

    @staticmethod
    def level(sound):
        blocks = sound[:len(sound) // STEP * STEP].reshape(-1, STEP)
        return 10 * np.log10((blocks ** 2).mean(1) + 1e-12)

    def profile(self, sheet, i):
        """Level of one labelled call on every microphone above its own quiet second, centred."""
        sound = self.band(sheet, sheet.start[i], max(sheet.end[i], sheet.start[i] + 0.05))
        level = 10 * np.log10((sound ** 2).mean(0) + 1e-12)
        return level - level.mean()


class Silences:
    """Loudest 50 ms in the five seconds before and after an opening, against the call itself."""

    def __init__(self, openings, channel, ears):
        self.o, self.channel, self.ears = openings, channel, ears

    def run(self, sample=250):
        rng = np.random.default_rng(5)
        usable = np.array([s.name not in UNREADABLE and s.end[i] + 6 < s.seconds and s.start[i] > 7
                           for s, i in self.o.where])
        return {name: self.summary(rng.permutation(np.flatnonzero(usable & flag))[:sample]) for name, flag in
                (("answered", self.o.replied), ("nobody", ~self.o.replied & ~self.o.again & (self.o.wait >= 5)))}

    def summary(self, rows):
        seen = []
        for n in rows:
            sheet, i = self.o.where[n]
            level = self.ears.level(self.ears.band(sheet, sheet.start[i] - 5, sheet.end[i] + 5)[:, self.channel[n]])
            on, off = 100, 100 + max(1, int((sheet.end[i] - sheet.start[i]) / 0.05))
            parts = level[on:off], level[10:on - 6], level[off + 4:]
            seen.append([p.max() - np.median(level[:on]) for p in parts])
        call, before, after = np.array(seen).T
        return {"openings": len(rows), "call_db": float(np.median(call)), "before_db": float(np.median(before)),
                "after_db": float(np.median(after)), "before_over_12_db": float(np.mean(before > 12)),
                "after_over_12_db": float(np.mean(after > 12)),
                "after_within_6_db_of_call": float(np.mean(after > call - 6))}


class ChangeOfBird:
    """An answer should reach the microphones differently from the opener; the opener's next call should not."""

    def __init__(self, openings, ears):
        self.o, self.ears = openings, ears

    def run(self, longest=1.0):
        out = {}
        for name, flag in (("answer_by_named_bird", self.o.replied & ~self.o.chorus), ("same_bird_again", self.o.again)):
            moved, switched = [], []
            for n in np.flatnonzero(flag & (self.o.wait <= longest)):
                sheet, i = self.o.where[n]
                if sheet.name in UNREADABLE:
                    continue
                a, b = self.ears.profile(sheet, i), self.ears.profile(sheet, i + 1)
                if len(a) < 2:
                    continue
                moved.append(np.abs(a - b).mean())
                switched.append(np.argmax(a) != np.argmax(b))
            out[name] = {"pairs": len(moved), "median_change_db": float(np.median(moved)),
                         "loudest_microphone_changed": float(np.mean(switched))}
        return out


def main():
    openings, ears = Openings(), Ears()
    channel = Sound(openings).saved["channel"]
    report = {"silences": Silences(openings, channel, ears).run(), "change_of_bird": ChangeOfBird(openings, ears).run()}
    (HERE / "second_audit_sound.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
