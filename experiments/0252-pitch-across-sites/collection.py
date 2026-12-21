"""Groups with independent evidence about behavior. Never export person names."""

import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0251-pitch-in-marked-crows"))
from notes import DATA, rows

# isort: split
from marked import by, file_path
from reviewed import data

OUT = DATA / "experiments" / HERE.name
CAP = 600


def person(name):
    z = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", name or "").casefold())
    if z in ("", "unknown", "anonymous", "anon"):
        return None
    return hashlib.sha256(z.encode()).hexdigest()[:16]


def raw_records():
    con = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    info = {}
    for (
        n,
        who,
        date,
        path,
        label,
        raw,
    ) in con.execute("""select id,recordist,date,file_path,call_type,raw from recordings
        where slug='american-crow' and downloaded=1 order by id"""):
        z = json.loads(raw)
        note = " ".join(
            [z.get("mediaNotes") or "", z.get("rmk") or "", label or ""]
        ).lower()
        info[n] = {
            "id": n,
            "who": person(who),
            "date": date,
            "path": path,
            "note": note,
            "nest": "begging calls from young in a nest" in note
            and date in {"2019-07-06", "2019-07-07"},
            "mention": bool(re.search(r"\bbeg(?:ging|s|ged)?\b", note)),
        }
    con.close()
    return info


def selection():
    h = raw_records()
    prior = {h[r["id"]]["who"] for r in rows(False)}
    prior.update(r["who"] for r in h.values() if r["nest"])
    secs = by(data()[0], "id")
    g = []
    for r in h.values():
        a = secs.get(r["id"], [])
        if not r["who"] or r["who"] in prior or (not a and not r["mention"]):
            continue
        if not r["path"] or not file_path(r["path"]).exists():
            continue
        f = sf.info(file_path(r["path"]))
        b = [v["start"] for v in a if v["beg"] and v["start"] < CAP]
        ordinary = [
            v["start"] for v in a if not v["beg"] and v["crow"] and v["start"] < CAP
        ]
        kind = (
            "review"
            if b
            else "mention"
            if r["mention"]
            else "other"
            if ordinary
            else "background"
        )
        if kind == "background":
            continue
        g.append(
            {k: r[k] for k in ("id", "who", "date", "path", "mention")}
            | {
                "beg": b,
                "ordinary": ordinary,
                "kind": kind,
                "seconds": f.duration,
                "fold": int(r["who"], 16) % 5,
            }
        )
    return g


def inventory(g):
    return {
        "files": len(g),
        "contributors": len(by(g, "who")),
        "reviewed_positive": sum(len(r["beg"]) for r in g),
        "reviewed_other": sum(len(r["ordinary"]) for r in g),
        "hours": sum(min(CAP, r["seconds"]) for r in g) / 3600,
        "capped": sum(r["seconds"] > CAP for r in g),
        "folders": dict(Counter(r["fold"] for r in g)),
    }


if __name__ == "__main__":
    g = selection()
    print(inventory(g))
    for name, v in by(g, "kind").items():
        print(name, inventory(v))
        print(np.percentile([r["seconds"] for r in v], [0, 25, 50, 75, 90, 99, 100]))
