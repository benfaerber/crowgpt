"""Count and describe the caws on each side of one onset."""

from dataclasses import dataclass, field
from itertools import product

import joblib
import numpy as np
from birds import Species
from caws import CrowJudge, EventFinder, Gate, Shape, Sound
from scan import DATA_DIR, EMBEDDINGS, SR, TIMELINES, BirdNet
from scipy.signal import butter, sosfiltfilt

BANDS = {"wide": (600.0, 4500.0), "low": (600.0, 2000.0)}
LOW_PASS = butter(6, (300, 2000), btype="band", fs=SR, output="sos")
START, END, PEAK, LEVEL, OVER, CROW, NEW, REST, CROW_LOW = range(9)
Span = tuple[float, float]


@dataclass(frozen=True)
class Estimator:
    """One way to turn judged sounds into a calling rate.

    `count` takes every sound that passes. `clear` leaves out the time covered by
    the newcomer, with a 0.1 s margin, and divides by the time that remains.
    """

    events: str
    rate: str
    pass_score: float

    COVERED = 0.1
    MARGIN_S = 0.1

    @property
    def name(self) -> str:
        return f"{self.events}|{self.rate}|{self.pass_score}"

    @classmethod
    def all(cls) -> list["Estimator"]:
        return [cls(*x) for x in product(BANDS, ("count", "clear"), (0.2, 0.35, 0.5))]

    def crow(self, rows: np.ndarray) -> np.ndarray:
        score = rows[:, CROW if self.events == "wide" else CROW_LOW]
        ok = score >= self.pass_score
        return ok & (rows[:, CROW] > rows[:, NEW]) if self.events == "wide" else ok

    def covered(self, heard: dict[str, np.ndarray]) -> list[Span]:
        spans = sorted((r[START] - self.MARGIN_S, r[END] + self.MARGIN_S)
                       for rows in heard.values() for r in rows if r[NEW] >= self.COVERED)
        merged = []
        for a, b in spans:
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
            else:
                merged.append((a, b))
        return merged

    def caws(self, heard: dict[str, np.ndarray], span: Span) -> np.ndarray:
        rows = heard[self.events]
        keep = self.crow(rows) & (rows[:, PEAK] >= span[0]) & (rows[:, PEAK] < span[1])
        if self.rate == "clear":
            for a, b in self.covered(heard):
                keep &= ~((rows[:, PEAK] >= a) & (rows[:, PEAK] <= b))
        return np.flatnonzero(keep)

    def seconds(self, heard: dict[str, np.ndarray], span: Span) -> float:
        total = span[1] - span[0]
        if self.rate == "clear":
            total -= sum(max(0.0, min(b, span[1]) - max(a, span[0])) for a, b in self.covered(heard))
        return total

    def change(self, heard: dict[str, np.ndarray], before: Span, after: Span) -> float:
        rates = []
        for span in (before, after):
            seconds = self.seconds(heard, span)
            if seconds < (span[1] - span[0]) / 3:
                return float("nan")
            rates.append((len(self.caws(heard, span)) + 0.5) / seconds)
        return float(np.log(rates[1] / rates[0]))


@dataclass
class Listener:
    """One BirdNET shared by every step that has to listen to a piece of sound."""

    species: Species = field(default_factory=Species)
    net: BirdNet = field(default_factory=BirdNet)

    def __post_init__(self):
        self.judge = CrowJudge(self.species, self.net)
        self.shape = Shape()

    def newcomers(self, kind: str, species: int) -> np.ndarray:
        if kind == "raptor":
            return self.species.raptor
        only = np.zeros(len(self.species.corvus), bool)
        only[species] = True
        return only

    def hear(self, audio: np.ndarray, before: Span, after: Span, newcomers: np.ndarray) -> dict[str, np.ndarray]:
        sound = Sound(audio, before[0], after[1])
        muffled = Sound(audio, before[0], after[1])
        muffled.audio = sosfiltfilt(LOW_PASS, muffled.audio).astype(np.float32)
        heard = {}
        for band, edges in BANDS.items():
            found = EventFinder(Gate(band=edges))(sound, before, [(before[0], after[1])])
            judged = [(*self.judge(sound, r[0], r[1], newcomers), self.judge(muffled, r[0], r[1], newcomers)[0])
                      for r in found]
            heard[band] = np.hstack([found, np.array(judged).reshape(-1, 4)])
        return heard

    def shapes(self, audio: np.ndarray, before: Span, after: Span, rows: np.ndarray) -> np.ndarray:
        sound = Sound(audio, before[0], after[1])
        return np.array([self.shape(sound, r) for r in rows]).reshape(-1, len(Shape.NAMES))


class Crowd:
    """0109's one-crow-or-several score, read from the saved embeddings."""

    def __init__(self):
        self.head = joblib.load(DATA_DIR / "experiments" / "0109-crow-count" / "count_head.joblib")

    def __call__(self, rid: int, span: Span, without: np.ndarray | None = None) -> float:
        line = np.load(TIMELINES / f"r{rid}.npz")
        keep = (line["start"] >= span[0] - 1e-3) & (line["start"] + 3 <= span[1] + 1e-3)
        if without is not None:
            keep[line["window"][without[line["species"]]]] = False
        if not keep.any():
            return float("nan")
        vectors = np.load(EMBEDDINGS / f"r{rid}.npy")[keep].astype(np.float32)
        return float(self.head.predict_proba(vectors)[:, 1].mean())


def quiet_background(audio: np.ndarray, span: Span, heard: dict[str, np.ndarray]) -> float:
    """Median level of 50 ms frames that hold no detected sound."""
    piece = audio[int(span[0] * SR):int(span[1] * SR)]
    hop = SR // 20
    level = 10 * np.log10(np.mean(piece[:len(piece) // hop * hop].reshape(-1, hop) ** 2, axis=1) + 1e-14)
    t = span[0] + (np.arange(len(level)) + 0.5) / 20
    busy = np.zeros(len(level), bool)
    for rows in heard.values():
        for start, end in rows[:, :2]:
            busy |= (t >= start - 0.1) & (t <= end + 0.1)
    return float(np.median(level[~busy])) if (~busy).sum() >= 10 else float("nan")
