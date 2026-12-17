"""Find the first moment a raptor, or an ordinary songbird, is heard in a recording with crows.

    pipelines/representation/.venv-birdnet/bin/python experiments/0321-when-a-raptor-starts/events.py

Writes candidates.json beside the timelines. Reads scans only, never counts a caw.
"""

import hashlib
import json
import re
import sqlite3
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass

import numpy as np
from birds import RangeModel, Species
from scan import DATA_DIR, HOP_S, OUT, TIMELINES
from scipy.signal import fftconvolve

START_CONF = 0.5
ABSENT_CONF = 0.2
MAX_SIDE_S = 15.0
MIN_SIDE_S = 9.0
ONSET_GAP_S = 1.5
MAX_SILENCE = 0.05
MAX_BACKGROUND_SHIFT_DB = 6.0
JAY_WINDOW_S = 30.0
SPLICE_DB = -100.0
SPLICE_FRAMES = 4
SAME_AUDIO = 0.95


@dataclass
class Event:
    id: int
    kind: str
    who: str
    half: int
    slug: str
    species: int
    name: str
    confidence: float
    onset: float
    side: float
    duration: float
    jay: bool
    path: str

    @property
    def before(self) -> tuple[float, float]:
        return self.onset - self.side, self.onset

    @property
    def after(self) -> tuple[float, float]:
        return self.onset + ONSET_GAP_S, self.onset + ONSET_GAP_S + self.side


class Recordings:
    """People, places and paths for every scanned recording."""

    def __init__(self):
        db = sqlite3.connect(f"file:{DATA_DIR / 'corvid.db'}?mode=ro", uri=True)
        self.rows = {r[0]: r[1:] for r in db.execute(
            """SELECT id, slug, recordist, group_key, lat, coalesce(lng, json_extract(raw, '$.lon')), file_path
               FROM recordings WHERE downloaded = 1""")}

    def person(self, rid: int) -> str:
        _, recordist, group, *_ = self.rows[rid]
        name = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", recordist or "").casefold())
        if name in ("", "unknown", "anonymous", "anon"):
            name = group or f"recording {rid}"
        return hashlib.sha256(name.encode()).hexdigest()[:16]

    def slug(self, rid: int) -> str:
        return self.rows[rid][0]

    def place(self, rid: int) -> tuple[float, float] | None:
        lat, lng = self.rows[rid][3:5]
        return None if lat is None or lng is None else (float(lat), float(lng))

    def path(self, rid: int) -> str:
        raw = self.rows[rid][5]
        return str(DATA_DIR / raw.split("/data/", 1)[1]) if "/data/" in raw else raw


class Finder:
    """Applies the plan's onset rules and keeps a tally of why files fall out."""

    def __init__(self):
        self.species = Species()
        self.range = RangeModel()
        self.recordings = Recordings()
        self.tally = Counter()
        self.seen = set()

    def all(self) -> list[Event]:
        found = []
        for path in sorted(TIMELINES.glob("r*.npz"), key=lambda p: int(p.stem[1:])):
            rid = int(path.stem[1:])
            if self.recordings.slug(rid) == "eurasian-jackdaw":
                continue
            line = np.load(path)
            self.tally["recordings"] += 1
            digest = str(line["audio_md5"])
            if digest in self.seen:
                self.tally["duplicate audio"] += 1
                continue
            self.seen.add(digest)
            event = self.first(rid, line)
            if event:
                found.append(event)
        return found

    def first(self, rid: int, line) -> Event | None:
        species, conf, window = line["species"], line["confidence"], line["window"]
        if (self.species.raptor[species] & (conf >= START_CONF)).any():
            return self.raptor(rid, line)
        if (self.species.any_raptor[species]).any():
            return None
        starts = []
        for s in np.unique(species[self.species.songbird[species] & (conf >= START_CONF)]):
            mine = species == s
            onset = self.onset(window[mine], conf[mine])
            if onset is not None:
                starts.append((onset, s))
        for onset, s in sorted(starts):
            event = self.event("placebo", rid, line, onset, s)
            if event:
                return event
        return None

    def raptor(self, rid: int, line) -> Event | None:
        self.tally["raptor at 0.5"] += 1
        mine = self.species.raptor[line["species"]]
        window, conf, species = line["window"][mine], line["confidence"][mine], line["species"][mine]
        onset = self.onset(window, conf)
        if onset is None:
            self.tally["raptor: faint earlier"] += 1
            return None
        near = (window >= onset) & (window <= onset + 1) & (conf >= START_CONF)
        return self.event("raptor", rid, line, onset, species[near][np.argmax(conf[near])])

    @staticmethod
    def onset(window: np.ndarray, conf: np.ndarray) -> int | None:
        strong = window[conf >= START_CONF].min()
        earlier = np.unique(window[(window < strong) & (conf >= ABSENT_CONF)])
        if len(earlier) == 0:
            return int(strong)
        return int(strong - 1) if list(earlier) == [strong - 1] else None

    def event(self, kind: str, rid: int, line, window: int, species: int) -> Event | None:
        onset, duration = float(line["start"][window]), float(line["duration_s"])
        side = min(MAX_SIDE_S, onset, duration - onset - ONSET_GAP_S)
        if side < MIN_SIDE_S:
            self.tally[f"{kind}: too near an end"] += 1
            return None
        start = line["start"]
        before = (start >= onset - side) & (start + 3 <= onset + 1e-3)
        after = (start >= onset + ONSET_GAP_S) & (start + 3 <= onset + ONSET_GAP_S + side + 1e-3)
        crow = np.zeros(len(start))
        mine = self.species.corvus[line["species"]]
        np.maximum.at(crow, line["window"][mine], line["confidence"][mine])
        if crow[before].max() < 0.5:
            self.tally[f"{kind}: no crow before"] += 1
            return None
        if max(line["zero_frac"][before].mean(), line["zero_frac"][after].mean()) > MAX_SILENCE:
            self.tally[f"{kind}: digital silence"] += 1
            return None
        if self.spliced(line, onset - side, onset + ONSET_GAP_S + side):
            self.tally[f"{kind}: joined with silence"] += 1
            return None
        if abs(self.background(line, onset - side, onset)
               - self.background(line, onset + ONSET_GAP_S, onset + ONSET_GAP_S + side)) > MAX_BACKGROUND_SHIFT_DB:
            self.tally[f"{kind}: background moved"] += 1
            return None
        place = self.recordings.place(rid)
        if place is None or not self.range.expects(species, *place):
            self.tally[f"{kind}: not expected there"] += 1
            return None
        jays = line["window"][self.species.jay[line["species"]]] * HOP_S
        who = self.recordings.person(rid)
        mine = (line["species"] == species) & (np.abs(line["window"] - window) <= 1)
        self.tally[f"{kind}: kept"] += 1
        return Event(rid, kind, who, int(who, 16) % 2, self.recordings.slug(rid), int(species),
                     self.species.common[species], float(line["confidence"][mine].max()), onset, side, duration,
                     bool((np.abs(jays - onset) <= JAY_WINDOW_S).any()), self.recordings.path(rid))

    @staticmethod
    def spliced(line, t0: float, t1: float) -> bool:
        silent = line["frame_db"][int(t0 * 20):int(t1 * 20), 0] < SPLICE_DB
        return bool((np.convolve(silent, np.ones(SPLICE_FRAMES), "valid") == SPLICE_FRAMES).any())

    @staticmethod
    def background(line, t0: float, t1: float) -> float:
        return float(np.percentile(line["frame_db"][int(t0 * 20):int(t1 * 20), 0].astype(float), 10))


class Reposts:
    """The same sound under another id or encoding: crow-band envelopes that line up."""

    def __init__(self):
        self.kept = []

    def __call__(self, event: Event) -> bool:
        line = np.load(TIMELINES / f"r{event.id}.npz")
        whole = line["frame_db"][:, 2].astype(float)
        piece = whole[int((event.onset - 7) * 20):int((event.onset + 8) * 20)]
        piece = (piece - piece.mean()) / (piece.std() + 1e-9)
        for other in self.kept:
            if len(other) >= len(piece) and self.best_match(piece, other) > SAME_AUDIO:
                return True
        self.kept.append(whole)
        return False

    @staticmethod
    def best_match(piece: np.ndarray, whole: np.ndarray) -> float:
        n = len(piece)
        dot = fftconvolve(whole, piece[::-1], "valid")
        total = np.cumsum(np.r_[0, whole])
        square = np.cumsum(np.r_[0, whole ** 2])
        mean = (total[n:] - total[:-n]) / n
        spread = np.sqrt(np.maximum((square[n:] - square[:-n]) / n - mean ** 2, 1e-9))
        return float((dot / (n * spread)).max())


def main():
    finder, reposts = Finder(), Reposts()
    events = []
    for event in sorted(finder.all(), key=lambda e: (e.kind != "raptor", e.id)):
        if reposts(event):
            finder.tally[f"{event.kind}: repost"] += 1
        else:
            events.append(event)
    (OUT / "candidates.json").write_text(json.dumps([asdict(e) for e in events], indent=1))
    people = {k: len({e.who for e in events if e.kind == k}) for k in ("raptor", "placebo")}
    (OUT / "candidate_tally.json").write_text(json.dumps({**finder.tally, "people": people}, indent=1))
    print(json.dumps({**finder.tally, "people": people}, indent=1))
    print(Counter(e.name for e in events if e.kind == "raptor").most_common())
    print(Counter(e.name for e in events if e.kind == "placebo").most_common(25))
    print(Counter(e.slug for e in events if e.kind == "raptor").most_common())


if __name__ == "__main__":
    main()
