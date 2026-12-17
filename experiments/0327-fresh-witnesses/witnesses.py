"""Remarks that mention movement or posture, read as text before any audio."""

import hashlib
import json
import os
import re
import sqlite3
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = Path(os.environ.get("CORPUS_DIR", REPO / "data"))
OUT = DATA / "experiments" / HERE.name

MOVING = re.compile(
    r"\b(?:fl(?:y\w*|ies|ew|ight\w*|own)|over-?fl\w*|overhead|soar\w*|circl\w*|airborne|glid\w*|"
    r"on the wing|wing-?beats?|mid-?air|in the air|pass(?:ed|ing|es)? (?:by|over|me|above)|"
    r"tak(?:es?|ing) off|took off|land(?:s|ed|ing)|migrat\w*|"
    r"vlieg\w*|vloog|vlogen|overvlieg\w*|(?:ü|ue)berfl\w*|flieg\w*|flog(?:en)?|im flug|kreis\w*|"
    r"en vol|vol|volant|survol\w*|vuelo|volando|vuela\w*|sobrevol\w*|in volo|volo|volava\w*|"
    r"flyg\w*|flög|flykt\w*|flukt|voo|voando|lot|lata\w*|przelot\w*|полет\w*|полёт\w*|лет\w*|пролет\w*)\b",
    re.I,
)
STILL = re.compile(
    r"\b(?:perch\w*|sit(?:s|ting)?|sat|stand(?:s|ing)?|stood|walk\w*|hopping|"
    r"(?:up)?on (?:the |a |an |top of )?(?:\w+ )?(?:wires?|branch\w*|roof\w*|fence|pole|post|tree\w*|"
    r"ground|lawn|chimney|lamp\w*|aerial|antenna|pylon|building|nest)|"
    r"in (?:the |a |an )?(?:\w+ )?(?:trees?|treetops?|bush\w*|canopy)|tree-?tops?|"
    r"sitz\w*|sa(?:ß|ss)\w*|zit\w*|zat|pos(?:é|ée|és|ado|ada|ato|ata)|perché\w*|sitter|satt|сид\w*)\b",
    re.I,
)
BEGGING = re.compile(
    r"\bbeg(?:s|ged|ging)?\b|juvenil\w*|fledg\w*|nestling\w*|\bchicks?\b|bettel\w*|bedel\w*|quémand\w*",
    re.I,
)


@dataclass(frozen=True)
class Witness:
    ref: str
    source: str
    slug: str
    who: str
    date: str
    path: str | None
    note: str
    moving: bool
    still: bool
    begging: bool


def person(name):
    key = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", name or "").casefold())
    if not key or key in {"unknown", "anonymous", "anon"}:
        return None
    return hashlib.sha256(key.encode()).hexdigest()[:16]


class Catalogue:
    """Read-only view of the corpus database."""

    GENERA = {"Corvus", "Coloeus"}

    def __init__(self, path=DATA / "corvid.db"):
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        self.db.row_factory = sqlite3.Row

    def _witness(self, row):
        raw = json.loads(row["raw"] or "{}")
        if row["source"] == "xeno_canto" and raw.get("gen") not in self.GENERA:
            return None
        note = " ".join((raw.get("rmk") or raw.get("mediaNotes") or "").split())
        who = person(row["recordist"])
        if not note or not who:
            return None
        return Witness(
            row["source_ref"], row["source"], row["slug"], who, row["date"] or "",
            row["file_path"], note, bool(MOVING.search(note)), bool(STILL.search(note)),
            bool(BEGGING.search(note)),
        )

    def witnesses(self, downloaded):
        rows = self.db.execute(
            "select * from recordings where source in ('xeno_canto','macaulay') "
            "and downloaded=? order by id", (int(downloaded),))
        return [w for w in map(self._witness, rows) if w and (w.moving or w.still)]


class Deck:
    """A shuffled, numbered set of remarks. Identical wording is read once."""

    def __init__(self, name, witnesses):
        self.name = name
        self.cards = {}
        for w in witnesses:
            if not w.begging:
                self.cards.setdefault(self._norm(w.note), []).append(w)
        salt = f"0327-{name}-"
        self.order = sorted(
            self.cards, key=lambda n: hashlib.sha256((salt + n).encode()).digest())

    @staticmethod
    def _norm(note):
        return re.sub(r"\W+", " ", note.casefold()).strip()

    @staticmethod
    def excerpt(note, limit=420):
        if len(note) <= limit:
            return note
        parts = re.split(r"(?<=[.!?;])\s+", note)
        kept = [p for p in parts if MOVING.search(p) or STILL.search(p)]
        return " / ".join(p[:limit] for p in kept)[:2 * limit]

    def save(self):
        OUT.mkdir(parents=True, exist_ok=True)
        private = [
            {"no": i, "members": [asdict(w) for w in self.cards[n]]}
            for i, n in enumerate(self.order, 1)
        ]
        (OUT / f"{self.name}-deck.json").write_text(json.dumps(private, ensure_ascii=False))
        lines = [f"{c['no']:04} {self.excerpt(c['members'][0]['note'])}" for c in private]
        (OUT / f"{self.name}-screen.txt").write_text("\n".join(lines) + "\n")
        return private


if __name__ == "__main__":
    catalogue = Catalogue()
    for name, downloaded in (("fresh", False), ("corpus", True)):
        found = catalogue.witnesses(downloaded)
        deck = Deck(name, found).save()
        usable = [w for w in found if not w.begging]
        print(name, len(found), "mention movement or posture,", len(usable), "without begging,",
              len({w.who for w in usable}), "people,", len(deck), "distinct texts")
