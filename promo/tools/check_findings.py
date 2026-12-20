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


class PercentRise(Reading):
    kind = "a ratio over 1, as a whole percent rise"

    def value(self):
        return int(100 * (self.raw() - 1.0) + 0.5)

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
    "finding.slow.middle": Share("0172-rhythm-direction", "test_trim/species/american-crow/accuracy/0"),
    "finding.slow.middle.runs": Whole("0172-rhythm-direction", "test_trim/runs"),
    "finding.slow.captive.ms": Milliseconds("0257-first-and-last-notes", "primary/slow/mean"),
    "finding.slow.captive.wins": Whole("0257-first-and-last-notes", "primary/slow/wins"),
    "finding.slow.captive.birds": Whole("0257-first-and-last-notes", "primary/birds"),
    "finding.slow.wild.ms": Milliseconds("0260-cued-and-natural-timing", "primary/slow/mean"),
    "finding.slow.wild.runs": Whole("0260-cued-and-natural-timing", "primary/sequences"),
    "finding.rattle.glide.hooded": Whole("0227-rattle-endings", "test/main/fall/after"),
    "finding.rattle.glide.hooded.of": Whole("0227-rattle-endings", "test/main/pairs"),
    "finding.rattle.glide.american": Whole("0227-rattle-endings", "archive/main/fall/after"),
    "finding.rattle.glide.american.of": Whole("0227-rattle-endings", "archive/main/pairs"),
    "finding.rattle.slow.start": Milliseconds("0216-fast-clock", "1/peak/primary/mean/1"),
    "finding.rattle.slow.end": Milliseconds("0216-fast-clock", "1/peak/primary/mean/0"),
    "finding.rattle.slow.dates": Whole("0216-fast-clock", "1/peak/primary/positive"),
    "finding.rattle.slow.dates.of": Whole("0216-fast-clock", "1/peak/primary/days"),
    "finding.beg.gesture": Share("0243-learn-from-gestures", "primary/display/rank"),
    "finding.beg.bands": Share("0254-between-harmonics", "primary/strong/rank"),
    "finding.beg.bands.wins": Whole("0254-between-harmonics", "primary/strong/win"),
    "finding.beg.bands.of": Whole("0254-between-harmonics", "primary/strong/stats/n"),
    "finding.contact.share": Share("0062-do-embeddings-rank-contact-calls", "auc_by_species/Hooded Crow"),
    "finding.contact.one": Share("0062-do-embeddings-rank-contact-calls", "recordist_control/Hooded Crow/auc"),
    "finding.perched.embed": Share(
        "0125-perched-flying-nonpredator",
        "primary3_three_way_archive/s1_perch_3way_and_pairs/pairwise/perched_predator_vs_non_predator_adult/crowd_residualised/auc",
    ),
    "finding.perched.cadence": Share(
        "0125-perched-flying-nonpredator",
        "primary3_three_way_archive/s4_bout_syntax_28d/pairwise/perched_predator_vs_non_predator_adult/crowd_residualised/auc",
    ),
    "finding.region.codec": Share("0624-can-the-codec-carry-a-region", "gate/verdict/codec"),
    "finding.region.gen": Share("0625-region-token", "calls/balanced/0", "replication/results.json"),
    "finding.region.west": Share("0625-region-token", "calls/west/0", "replication/results.json"),
    "finding.region.east": Share("0625-region-token", "calls/east/0", "replication/results.json"),
    "finding.region.draws": Whole("0625-region-token", "draws", "replication/results.json"),
    "finding.tag.rise": PercentRise("0514-a-burst-or-a-cut", "all/ratios/full"),
    "finding.tag.unseen": PercentRise("0514-a-burst-or-a-cut", "other/ratios/full"),
    "finding.rook.share": Share("0340-social-timing", "primary/score/first_second"),
    "finding.rook.neighbors": Share("0353-perch-neighbors", "mate/rank/0"),
    "finding.jackdaw.voice": Share("0446-same-length-voices", "forward/5/results/start/score"),
    "finding.jackdaw.food": Whole("0457-which-visit-had-food", "comparisons/all/beg_seconds/wins"),
    "finding.jackdaw.food.of": Whole("0457-which-visit-had-food", "comparisons/all/beg_seconds/n"),
    "finding.jay.raptor": Share("0371-seen-or-heard", "raptor/mean"),
    "finding.magpie.threat": Share("0378-which-threat", "length/score"),
    "finding.rank.wins": Whole("0437-three-crows", "calls/scores/primary/by_month/correct"),
    "finding.rank.of": Whole("0437-three-crows", "calls/scores/primary/by_month/n"),
    "finding.raven.wins": Whole("0439-raven-audience", "by_aggressor/wins"),
    "finding.raven.of": Whole("0439-raven-audience", "by_aggressor/comparisons"),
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
