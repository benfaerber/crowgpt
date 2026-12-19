"""Checks the Findings page's figures against the experiments they came from.

The page's numbers are the `finding.*` entries in promo/stats.json, typed by
hand. Each one is listed here with the result file and the place in it that it
was read from, and this exits 1 when one no longer matches, or when its printed
text no longer matches its own value.

A result file that is not on this machine is reported as unchecked and changes
nothing: a source that is missing is not a source that says zero.

One figure is measured here and nowhere else: when each caw starts in the clip
the site already plays, which the page draws beside the archive averages.

    make -C promo findings
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal

PROMO = Path(__file__).resolve().parents[1]
EXPERIMENTS = PROMO.parent / "experiments"
STATS = PROMO / "stats.json"
CLIP = PROMO / "src" / "assets" / "calls" / "call.mp3"


class Reading:
    """One number in one experiment's result file."""

    def __init__(self, folder, path, file="results.json"):
        self.file = EXPERIMENTS / folder / file
        self.path = path.split("/")

    def raw(self):
        found = json.loads(self.file.read_text())
        for step in self.path:
            found = found[int(step)] if isinstance(found, list) else found[step]
        return found


class Whole(Reading):
    kind = "a count"

    def value(self):
        raw = self.raw()
        return int(sum(raw)) if isinstance(raw, list) else int(raw)

    def text(self, value):
        return f"{value:,}"


class Share(Reading):
    kind = "a share, as a whole percent"

    def value(self):
        return int(100 * self.raw() + 0.5)

    def text(self, value):
        return f"{value}%"


class Milliseconds(Reading):
    kind = "milliseconds"

    def value(self):
        return int(round(abs(self.raw())))

    def text(self, value):
        return str(value)


class Intervals(Reading):
    kind = "milliseconds between one caw starting and the next"

    def value(self):
        return [int(round(interval)) for interval in self.raw()]

    def text(self, value):
        return ", ".join(map(str, value[:-1])) + f" and {value[-1]}"


class ClipOnsets:
    """When each caw starts in the site's own clip, in milliseconds from the first."""

    kind = "milliseconds from the first caw"
    RATE = 44100
    FRAME = 441
    BAND = (500, 4000)
    QUIET_PERCENTILE = 15
    CLEAR_DB = 12
    SHORTEST_FRAMES = 5
    file = CLIP

    def value(self):
        starts = self.starts()
        return [start - starts[0] for start in starts]

    def text(self, value):
        seconds = [f"{(b - a) / 1000:.2f}" for a, b in zip(value, value[1:])]
        return ", ".join(seconds[:-1]) + f" and {seconds[-1]}"

    def starts(self):
        level = self._level()
        loud = level > np.percentile(level, self.QUIET_PERCENTILE) + self.CLEAR_DB
        edges = np.flatnonzero(np.diff(np.concatenate([[0], loud.astype(int), [0]])))
        return [
            int(round(start * self.FRAME * 1000 / self.RATE))
            for start, stop in zip(edges[::2], edges[1::2])
            if stop - start >= self.SHORTEST_FRAMES
        ]

    def _level(self):
        decoded = subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-i", str(self.file), "-f", "f32le", "-ac", "1", "-ar", str(self.RATE), "-"],
            capture_output=True,
            check=True,
        ).stdout
        wave = np.frombuffer(decoded, dtype=np.float32)
        band = signal.sosfiltfilt(signal.butter(4, self.BAND, btype="band", fs=self.RATE, output="sos"), wave)
        frames = band[: len(band) // self.FRAME * self.FRAME].reshape(-1, self.FRAME)
        return 10 * np.log10((frames**2).mean(axis=1) + 1e-12)


class ClipLead(ClipOnsets):
    """How far into the clip its first caw starts, so the page can keep time with it."""

    kind = "milliseconds into the file"

    def value(self):
        return self.starts()[0]

    def text(self, value):
        return str(value)


SLOWING, AGAIN = "0141-caw-timing", "0347-do-caws-slow-by-a-second-detector"
LAST = "test/american-crow/onset_last_longer"

READINGS = {
    "finding.slow.share": Share(SLOWING, f"{LAST}/mean"),
    "finding.slow.runs": Whole(SLOWING, f"{LAST}/rows"),
    "finding.slow.people": Whole(SLOWING, f"{LAST}/n"),
    "finding.slow.again": Share(AGAIN, "last_against_previous/share_last_longer"),
    "finding.slow.again.runs": Whole(AGAIN, "last_against_previous/runs"),
    "finding.slow.again.people": Whole(AGAIN, "last_against_previous/recordists"),
    "finding.slow.intervals": Intervals("0145-where-do-calls-slow", "american/profiles/6/intervals"),
    "finding.slow.intervals.runs": Whole("0145-where-do-calls-slow", "american/profiles/6/n"),
    "finding.slow.again.intervals": Intervals(AGAIN, "first_five_intervals/first_five_intervals_ms"),
    "finding.slow.again.intervals.runs": Whole(AGAIN, "first_five_intervals/runs"),
    "finding.slow.step": Milliseconds("0148-why-do-caws-slow", "test/all/interval/mean"),
    "finding.slow.step.gap": Milliseconds("0148-why-do-caws-slow", "test/all/gap/mean"),
    "finding.slow.step.caw": Milliseconds("0148-why-do-caws-slow", "test/all/duration/mean"),
    "finding.slow.step.again": Milliseconds(AGAIN, "first_five_intervals/ms_added_per_step"),
    "finding.slow.reset.first": Milliseconds("0162-tempo-reset", "test/main/means/0"),
    "finding.slow.reset.last": Milliseconds("0162-tempo-reset", "test/main/means/1"),
    "finding.slow.reset.next": Milliseconds("0162-tempo-reset", "test/main/means/2"),
    "finding.slow.reset.share": Share("0162-tempo-reset", "test/drop_rate/means/0", "check.json"),
    "finding.slow.species": Whole("0171-slowing-across-species", "additional_all/5/positive"),
    "finding.slow.species.of": Whole("0171-slowing-across-species", "additional_all/5/species"),
    "finding.open.fast": Share("0149-stop-by-time-or-count", "test/3/strata/0/observed"),
    "finding.open.slow": Share("0149-stop-by-time-or-count", "test/3/strata/4/observed"),
    "finding.voice.right": Whole("0180-unseen-named-calls", "scores/spectrum/correct"),
    "finding.voice.of": Whole("0180-unseen-named-calls", "test"),
    "finding.rattle.share": Share("0213-rattle-transfer", "main/score/auc"),
    "finding.rattle.fall": Whole("0215-finding-the-suffix", "1/main/after_yes"),
    "finding.rattle.fall.of": Whole("0215-finding-the-suffix", "1/main/primary/n"),
    "finding.rattle.pulse": Whole("0249-beyond-regular-rattles", "pairs/all/within_10"),
    "finding.rattle.pulse.of": Whole("0249-beyond-regular-rattles", "pairs/all/n"),
    "finding.beg.dates": Whole("0142-begging-or-foraging", "request/raw/paired_wins"),
    "finding.beg.dates.of": Whole("0142-begging-or-foraging", "request/raw/paired_dates"),
    "finding.crowd.share": Share("0112-does-crowgpt-hear-what-birdnet-misses", "S3_crowd_inside_type/crowgpt_b4/mean/auc"),
    "finding.flight.share": Share("0327-fresh-witnesses", "primary/score"),
    "finding.pair.right": Whole("0262-repeatable-handoffs", "original/held_out/quick/correct"),
    "finding.pair.of": Whole("0262-repeatable-handoffs", "original/held_out/quick/n"),
    "finding.pair.earlier": Whole("0262-repeatable-handoffs", "original/earlier/quick/correct"),
    "finding.pair.earlier.of": Whole("0262-repeatable-handoffs", "original/earlier/quick/n"),
    "finding.clip.onsets": ClipOnsets(),
    "finding.clip.lead": ClipLead(),
}


class Ledger:
    """Every checked figure on the page beside what its source says today."""

    def __init__(self, figures, readings=READINGS):
        self.figures = figures
        self.readings = readings
        self.drifted = []
        self.unchecked = []
        self.by_hand = sorted(
            key for key in figures if key.startswith("finding.") and key not in readings
        )

    def check(self):
        for key, reading in self.readings.items():
            try:
                want = reading.value()
            except FileNotFoundError:
                self.unchecked.append((key, reading.file))
                continue
            have = self.figures.get(key, {})
            if have.get("value") != want:
                self.drifted.append(f"{key}: has {have.get('value')!r}, {self._named(reading)} says {want!r}")
            elif have.get("text") != reading.text(want):
                self.drifted.append(f"{key}: prints {have.get('text')!r}, its value reads {reading.text(want)!r}")
        return self

    @staticmethod
    def _named(reading):
        return str(reading.file.relative_to(PROMO.parent))

    def report(self):
        print(f"{len(self.readings) - len(self.drifted) - len(self.unchecked)} of {len(self.readings)} figures match their source")
        for key, file in self.unchecked:
            print(f"  unchecked {key}: {file.relative_to(PROMO.parent)} is not here")
        if self.by_hand:
            print(f"  by hand   {', '.join(self.by_hand)}")
        for line in self.drifted:
            print(f"  drifted   {line}")
        return 1 if self.drifted else 0


def main():
    figures = json.loads(STATS.read_text())["figures"]
    sys.exit(Ledger(figures).check().report())


if __name__ == "__main__":
    main()
