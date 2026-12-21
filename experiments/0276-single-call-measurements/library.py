"""Catalog partitions. No American Crow or tag-test recordist trains the score."""

import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0275-described-situations"))
from situations import DATA, by, save, who

OUT = DATA / "experiments" / HERE.name
CACHE = OUT / "items"
TAGS = {"flight call": 0, "alarm call": 1}
CAP = 90


def condition(raw):
    terms = {s.strip().lower() for s in (raw["type"] or "").split(",")}
    classes = TAGS.keys() & terms
    if len(classes) != 1:
        return None
    if terms & {"nocturnal flight call", "song", "begging call", "begging calls"}:
        return None
    if raw.get("playback-used") == "yes":
        return None
    return TAGS[next(iter(classes))]


def catalog():
    links = json.loads(
        (OUT.with_name("0270-check-clock-alternatives") / "audited.json").read_text()
    )
    typed = by([r for r in links if r["usable"]], "ref")
    avoid = set(by(links, "ref"))
    notes = json.loads(
        (OUT.with_name("0275-described-situations") / "classified.json").read_text()
    )
    americana = [
        {
            k: r[k]
            for k in ["id", "who", "path", "event", "party", "posture", "no", "date"]
        }
        | {"role": "notes", "species": "american-crow", "spans": []}
        for r in notes
    ]
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    pool = []
    for (
        n,
        species,
        ref,
        person,
        raw,
    ) in db.execute("""select id,slug,source_ref,recordist,raw from recordings
         where slug in ('carrion-crow','hooded-crow') and source='xeno_canto' order by id"""):
        d = json.loads(raw)
        target = condition(d)
        if target is None or not who(person):
            continue
        path = DATA / "species" / species / "audio" / (ref + ".mp3")
        if not path.is_file():
            continue
        rows = typed.get(ref, [])
        if ref in avoid and not rows:
            continue
        spans = sorted(
            (e["full_on"], e["full_off"], f["strict"])
            for f in rows
            for e in f["events"]
        )
        assert not rows or species == "carrion-crow"
        pool.append(
            {
                "id": n,
                "ref": ref,
                "path": str(path),
                "species": species,
                "who": who(person),
                "date": d["date"],
                "target": target,
                "seen": d["animal-seen"] == "yes",
                "role": "tags" if rows else "train",
                "spans": spans,
                "strict": any(p[2] for p in spans),
            }
        )
    db.close()
    blocked = {r["who"] for r in pool + americana if r["role"] != "train"}
    rows = [
        r for r in pool if r["role"] != "train" or r["who"] not in blocked
    ] + americana
    assert len(rows) == len(by(rows, "id"))
    assert not {r["who"] for r in rows if r["role"] == "train"} & blocked
    return rows


def inventory(rows):
    out = {}
    for role, group in by(rows, "role").items():
        out[role] = {
            "files": len(group),
            "people": len(by(group, "who")),
            "species": Counter(r["species"] for r in group),
        }
        key = "event" if role == "notes" else "target"
        out[role]["groups"] = {
            k: {
                "files": len(v),
                "people": len(by(v, "who")),
                "strict": sum(bool(r.get("strict")) for r in v),
            }
            for k, v in by(group, key).items()
        }
    return out


def path(r):
    return CACHE / f"{r['id']}.npz"


if __name__ == "__main__":
    rows = catalog()
    save(OUT / "library.json", rows)
    print(inventory(rows))
