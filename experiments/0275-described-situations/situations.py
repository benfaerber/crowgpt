"""Read notes without tags or links to the acoustic results."""

import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0236-marked-american-crows"))
from marked import DATA, by, file_path, save

OUT = DATA / "experiments" / HERE.name
PERCHED = r"\b(?:perch\w*|sitting|sat|in (?:a |the )?tree|on (?:the )?ground|standing|on (?:a |the )?(?:wire|branch|pole|fence|roof)|sitz\w*|saß|sits|assise|posé\w*|posée\w*)\b"
FLIGHT = r"\b(?:fl(?:y(?:ing|over|ing over|[- ]?by|[- ]?over|offs?)?|ew|ies|ying|own)|flights?|airborne|overhead|soar\w*|circli\w*|on the wing|wingbeats?|wing beats?|passing (?:over|by)|in midair|taking off|took off|leav\w*|landing|landed)\b"
THREAT = r"\b(?:\w*hawk\w*|hawk|\w*owl\w*|mob(?:b\w*|s)?|buzzard|raptor\w*|eagle\w*|falcon\w*|peregrine|osprey|kestrel|kite|buteo|merlin|harrier|accipiter|ghow|rtha|coha|ssha|rsha|pefa|baea|bado|barowl|bald eag\w*|rs hawk|attac\w*|chased?|chasing|harass\w*|harrass\w*|alarm\w*|defend\w*)\b"


def who(s):
    k = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", s or "").casefold())
    return (
        hashlib.sha256(k.encode()).hexdigest()[:16]
        if k and k not in ["unknown", "anonymous", "anon"]
        else None
    )


def sources():
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    q = db.execute("""select id,file_path,date,recordist,raw from recordings
    where source='macaulay' and slug='american-crow' and downloaded=1 order by id""")
    rows = []
    for n, p, date, name, raw in q:
        person = who(name)
        text = " ".join((json.loads(raw).get("mediaNotes") or "").split())
        flags = [
            bool(re.search(term, text.lower())) for term in (THREAT, FLIGHT, PERCHED)
        ]
        if not person or not any(flags) or not p or not file_path(p).exists():
            continue
        rows.append(
            {
                "id": n,
                "path": str(file_path(p)),
                "date": date,
                "who": person,
                "note": text,
                "threat": flags[0],
                "flight": flags[1],
                "still": flags[2],
            }
        )
    db.close()
    return rows


def eligible(rows):
    return {
        k
        for k, v in by(rows, "who").items()
        if any(r["threat"] for r in v)
        and any(not r["threat"] and (r["flight"] or r["still"]) for r in v)
    }


def order(rows, paired=True):
    people = eligible(rows)
    h = sorted(
        [v for v in rows if (v["who"] in people) == paired],
        key=lambda v: hashlib.sha256(("0275-" + str(v["id"])).encode()).digest(),
    )
    return [r | {"no": j} for j, r in enumerate(h, 1)]


def digest(rows):
    return hashlib.sha256(
        json.dumps(
            [(r["id"], r["who"], r["note"]) for r in rows], ensure_ascii=False
        ).encode()
    ).hexdigest()


def display(rows):
    return "\n".join(f"{r['no']:03} {r['note']}" for r in rows) + "\n"


if __name__ == "__main__":
    allrows = sources()
    deck = order(allrows)
    save(OUT / "private.json", deck)
    (OUT / "screen.txt").write_text(display(deck))
    print(len(allrows), len(deck), len(eligible(allrows)), digest(deck))
