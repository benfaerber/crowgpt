"""Label tables of two rook colonies, openings, answers and fair comparisons."""

import csv
import json
import re
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCE = REPO / "data" / "research" / "outside-rook-identity-context"
OUT = REPO / "data" / "experiments" / HERE.name

QUIET, WINDOW = 5.0, 5.0
UNNAMED = {"Inc", "Ignore"}
CHORUS = "Pls"
DISTURBED = re.compile(r"react|respon|spook|panic|alert|startl|alarm|fight|chas|quarrel", re.I)

DEVELOPMENT = ("Gigi", "Balbo", "Brain", "Pomme", "Elie", "Osiris", "Tom", "Braad")


@dataclass(frozen=True)
class Label:
    start: float
    end: float
    who: str
    song: bool
    event: str

    @property
    def named(self):
        return self.who not in UNNAMED and self.who != CHORUS

    def is_call_by_other(self, bird):
        return not self.song and self.who != bird and self.who not in UNNAMED


@dataclass
class Recording:
    name: str
    colony: str
    seconds: float
    labels: list
    notes: list = field(default_factory=list)

    @property
    def path(self):
        return SOURCE / "audio" / f"{self.name}.flac"

    @cached_property
    def starts(self):
        return np.array([x.start for x in self.labels])

    @cached_property
    def ends(self):
        return np.array([x.end for x in self.labels])

    @cached_property
    def gaps(self):
        """Stretches with no label: (start, end)."""
        gaps, reached = [], 0.0
        for label in self.labels:
            if label.start > reached:
                gaps.append((reached, label.start))
            reached = max(reached, label.end)
        if self.seconds > reached:
            gaps.append((reached, self.seconds))
        return gaps

    def after(self, time):
        return self.labels[int(np.searchsorted(self.starts, time)):]

    def disturbed(self, time, reach=10.0):
        return any(abs(at - time) <= reach and DISTURBED.search(text) for at, text in self.notes)


class Situation:
    """What the observer wrote about the caller, without anything about who called next."""

    NAMES = ("alone", "company", "nest", "flying", "begging", "unseen", "unmarked")

    @classmethod
    def read(cls, event):
        text = event.replace("(in_Pls)", "").replace("in_Pls", "").strip("_ ")
        flags = {
            "alone": bool(re.match(r"a[pgn]", text)),
            "company": bool(re.match(r"c[A-Z]", text)),
            "nest": bool(re.search(r"nest|n[A-Z]{2}", text)),
            "flying": bool(re.search(r"flight|fly", text)),
            "begging": "begging" in text or "bebe" in text or "bab" in text,
            "unseen": "unseen" in text,
            "unmarked": not text or "unmarked" in text,
        }
        return [float(flags[name]) for name in cls.NAMES]

    @staticmethod
    def neighbours(event):
        found = re.match(r"c([A-Z]+)", event)
        return found[1] if found else ""


@dataclass
class Opening:
    recording: Recording
    index: int
    quiet: float
    wait: float
    ending: str

    @property
    def label(self):
        return self.recording.labels[self.index]

    @property
    def bird(self):
        return self.label.who

    @property
    def answered(self):
        return self.ending == "answer"

    @property
    def next(self):
        return self.recording.labels[self.index + 1]

    @property
    def key(self):
        return f"{self.recording.name}@{self.label.start:.6f}"

    def recent(self, seconds=60.0):
        before = [x for x in self.recording.labels[:self.index] if x.end >= self.label.start - seconds]
        return [sum(not x.song and x.who != self.bird for x in before),
                sum(not x.song and x.who == self.bird for x in before),
                sum(x.song for x in before)]


class Colony:
    def __init__(self):
        seconds = self._durations()
        self.recordings = [self._read(path, seconds[path.stem])
                           for path in sorted((SOURCE / "labels" / "clean_labels").glob("*.tsv"))
                           if path.stem in seconds]
        self._letter()

    def _letter(self):
        """Colony A is the one with more named birds."""
        birds = defaultdict(set)
        for r in self.recordings:
            birds[r.colony] |= {x.who for x in r.labels if x.named}
        letters = dict(zip(sorted(birds, key=lambda c: -len(birds[c])), "AB"))
        for r in self.recordings:
            r.colony = letters[r.colony]

    @staticmethod
    def _durations():
        cache = OUT / "durations.json"
        if not cache.exists():
            OUT.mkdir(parents=True, exist_ok=True)
            found = {}
            for path in sorted((SOURCE / "audio").glob("*.flac")):
                shown = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "stream=duration", "-of", "json", str(path)],
                    capture_output=True, check=True).stdout
                found[path.stem] = float(json.loads(shown)["streams"][0]["duration"])
            cache.write_text(json.dumps(found, indent=1))
        return json.loads(cache.read_text())

    @staticmethod
    def _read(path, seconds):
        with open(path, newline="") as handle:
            rows = list(csv.DictReader(handle, delimiter="\t"))
        labels = sorted((Label(float(r["Start"]), float(r["End"]), r["Source"], r["Song"] == "TRUE", r["Event"])
                         for r in rows), key=lambda x: (x.start, x.end))
        notes = []
        for line in (SOURCE / "labels" / "labels" / f"{path.stem}.txt").read_text().splitlines():
            parts = line.split("\t")
            if len(parts) > 2:
                notes.append((float(parts[0]), parts[2]))
        return Recording(path.stem, rows[0]["Colony"], seconds, labels, notes)

    @cached_property
    def colony_of(self):
        return {x.who: r.colony for r in self.recordings for x in r.labels if x.named}

    @cached_property
    def openings(self):
        return [o for r in self.recordings for o in self._openings(r)]

    @staticmethod
    def _openings(recording):
        reached = 0.0
        for i, label in enumerate(recording.labels):
            quiet, reached = label.start - reached, max(reached, label.end)
            if not label.named or label.song or quiet < QUIET:
                continue
            follower = recording.labels[i + 1] if i + 1 < len(recording.labels) else None
            if follower and follower.start < label.end:
                continue
            wait, ending = min(WINDOW, recording.seconds - label.end), "nobody"
            if follower and follower.start - label.end <= wait:
                wait = follower.start - label.end
                ending = ("again" if follower.who == label.who else
                          "answer" if follower.is_call_by_other(label.who) else "unclear")
            yield Opening(recording, i, quiet, wait, ending)

    def counts(self):
        return {c: dict(Counter(o.ending for o in self.openings if o.recording.colony == c))
                for c in "AB"}


class Fair:
    """Answered openings set against the same bird's, in the same recording, that waited as long."""

    def __init__(self, strata, wait, answered):
        self.strata, self.wait, self.answered = np.asarray(strata), np.asarray(wait), np.asarray(answered, bool)
        members = defaultdict(list)
        for i, s in enumerate(self.strata):
            members[s].append(i)
        self.members = {s: np.array(m) for s, m in members.items()}
        winners, losers, weight, self.events = [], [], [], []
        for i in np.flatnonzero(self.answered):
            group = self.members[self.strata[i]]
            rivals = group[(self.wait[group] >= self.wait[i]) & (group != i)]
            rivals = rivals[~(self.answered[rivals] & (self.wait[rivals] == self.wait[i]))]
            if len(rivals):
                self.events.append(i)
                winners += [i] * len(rivals)
                losers += list(rivals)
                weight += [1 / len(rivals)] * len(rivals)
        self.events = np.array(self.events, int)
        self.winners, self.losers = np.array(winners, int), np.array(losers, int)
        self.weight = np.array(weight)
        self.slot = np.searchsorted(self.events, self.winners)

    @classmethod
    def of(cls, openings):
        return cls([f"{o.bird}|{o.recording.name}" for o in openings],
                   [o.wait for o in openings], [o.answered for o in openings])

    def each(self, score):
        gap = score[self.winners] - score[self.losers]
        wins = (gap > 0) + 0.5 * (gap == 0)
        return np.bincount(self.slot, wins * self.weight, minlength=len(self.events))

    def shuffled(self, score, rng):
        out = score.copy()
        for group in self.members.values():
            out[group] = score[rng.permutation(group)]
        return out
