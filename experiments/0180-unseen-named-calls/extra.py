"""Select additional unambiguous caller descriptions without listening to clips."""

import json
import pickle
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0179-voice-across-dates"))
from voice import DATA, F, compute, original

OUT = DATA / HERE.name


def candidates():
    names = {r["bird"]: r["sex"] for r in original()}
    cases = json.loads(
        (HERE.parent / "0150-when-does-the-partner-enter/cases.json").read_text()
    )
    skip = {int(k) for g in cases.values() for k in g} | {r["id"] for r in F.solo()}
    for r in F.corpus():
        if r["id"] in skip:
            continue
        text = " ".join(r["text"].split(": ")[-1].split())
        if "?" in text or re.search(r"juvenile|fledgling", r["stage"], re.IGNORECASE):
            continue
        hits = re.findall(r'"([^"]+)"', text)
        if len(hits) != 1 or hits[0] not in names or r["sex"] != names[hits[0]]:
            continue
        reduced = text.replace('"' + hits[0] + '"', "BIRD")
        if not re.fullmatch(
            r"(?:(?:A |An |The )?(?:female |male )?(?:Hooded crow )?\(?(?:\*Corvus cornix\* / )?BIRD\)? (?:calls|caws|reports|warns)(?: (?:for attention|once|twice|several times|\([a-zA-Z, /-]+\)))?|(?:A |An )?[a-zA-Z -]+ calls? of a (?:female|male) Hooded crow \(BIRD\)|A (?:male|female) Hooded crow calls \(BIRD / [a-z -]+\))\.?\s*",
            reduced,
            re.IGNORECASE,
        ):
            continue
        if re.search(
            r"other|another|answers|respond|partner|crows|duet|and a |nestling|begg",
            reduced,
            re.IGNORECASE,
        ):
            continue
        yield r | {"bird": hits[0], "kind": "extra"}


def main():
    rows = list(candidates())
    print(len(rows), Counter(r["bird"] for r in rows))
    print(
        Counter(
            re.sub('"[^"]+"', "BIRD", r["text"].split(": ")[-1]) for r in rows
        ).most_common(6)
    )
    if "--extract" not in sys.argv:
        return
    known = {r["sha"] for r in original()}
    extra = []
    feat = {}
    with F.Run("0180 independent descriptions", ["extract"]).stage("extract") as stage:
        for i, r in enumerate(rows, 1):
            t = F.extract(r)
            if t["sha"] not in known and t.get("spans"):
                known.add(t["sha"])
                extra.append(t)
                feat[t["id"]] = compute(r, t)
            if i % 10 == 0 or i == len(rows):
                stage.update(i, len(rows))
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "data.pkl").write_bytes(pickle.dumps((extra, feat)))
    print(len(extra), Counter(q["bird"] for q in extra))


def additional():
    return pickle.loads((OUT / "data.pkl").read_bytes())


if __name__ == "__main__":
    main()
