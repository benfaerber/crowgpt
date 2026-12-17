"""Join the reader's judgments to recordings, and decide who can train or test."""

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from witnesses import HERE, OUT, Catalogue, Deck

JUDGMENT = re.compile(r"(\d+)([FPB])([1MU])(A?)$")
CAP = 12


def parse(files):
    verdicts = {}
    for path in files:
        for token in Path(path).read_text().split():
            no, motion, party, alarm = JUDGMENT.match(token).groups()
            if int(no) in verdicts:
                raise ValueError(f"{path}: {no} judged twice")
            verdicts[int(no)] = (motion, party, "A" if alarm else "-")
    return verdicts


def write(name, files):
    """One committed row per recording: its number and the verdict, no text or name."""
    deck = json.loads((OUT / f"{name}-deck.json").read_text())
    verdicts = parse(files)
    rows = []
    for card in deck:
        motion, party, context = verdicts.get(card["no"], ("U", "U", "-"))
        rows += [(m["source"], m["ref"], motion, party, context) for m in card["members"]]
    with open(HERE / f"labels-{name}.tsv", "w", newline="") as out:
        table = csv.writer(out, delimiter="\t", lineterminator="\n")
        table.writerow(["source", "ref", "motion", "party", "context"])
        table.writerows(sorted(rows))
    return rows


class Sample:
    """Labelled recordings in the plan's F-against-P comparison."""

    def __init__(self, name):
        with open(HERE / f"labels-{name}.tsv") as src:
            self.labels = {(r["source"], r["ref"]): r for r in csv.DictReader(src, delimiter="\t")}
        deck = json.loads((OUT / f"{name}-deck.json").read_text())
        self.members = {(m["source"], m["ref"]): m for c in deck for m in c["members"]}

    def eligible(self, exclude=frozenset()):
        cells = defaultdict(list)
        for key, label in self.labels.items():
            m = self.members[key]
            if label["motion"] in "FP" and label["context"] == "-" and m["who"] not in exclude:
                cells[(m["who"], m["slug"], label["motion"])].append(m | label)
        order = lambda r: hashlib.sha256(f"0327-{r['source']}-{r['ref']}".encode()).digest()
        return [r for cell in sorted(cells) for r in sorted(cells[cell], key=order)[:CAP]]

    def people(self):
        return {r["who"] for r in self.eligible()}


def describe(rows):
    for key in ("F", "P"):
        mine = [r for r in rows if r["motion"] == key]
        print(key, len(mine), "recordings", len({r["who"] for r in mine}), "people",
              Counter(r["slug"] for r in mine).most_common(8))


def training_deck():
    """Corpus remarks from people who supply no fresh comparison recording."""
    tested = Sample("fresh").people()
    found = [w for w in Catalogue().witnesses(True) if w.who not in tested]
    per = defaultdict(list)
    for w in found:
        if not w.begging:
            per[w.who, w.moving, w.still].append(w)
    kept = [w for group in per.values() for w in sorted(
        group, key=lambda w: hashlib.sha256(w.ref.encode()).digest())[:CAP]]
    cards = Deck("corpus", kept).save()
    print(len(found), "corpus remarks from untested people,", len(kept), "after the cap,",
          len({w.who for w in kept}), "people,", len(cards), "distinct texts")
