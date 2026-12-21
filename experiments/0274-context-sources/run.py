"""Inventory labels and distinguish recording tags from observed behavior."""

import csv
import hashlib
import json
import os
import sqlite3
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data"))
OUT = DATA / "experiments" / HERE.name
sys.path.insert(0, str(HERE.parent / "0236-marked-american-crows"))
from marked import by, save


def database():
    return sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)


def species():
    db = database()
    h = {
        ref: json.loads(raw)
        for ref, raw in db.execute(
            "select source_ref,raw from recordings where source='xeno_canto' and slug='carrion-crow'"
        )
    }
    db.close()
    return h


def summary(v, refs):
    d = {"rows": len(v), "files": len(by(v, "filepath"))}
    if not v:
        return d
    if "xc_id" in v[0]:
        d.update(
            contributors=len(by(v, "xc_recordist")),
            local_files=len({r["xc_id"] for r in v if r["xc_id"] in refs}),
        )
    return d


def audit(refs):
    release = json.loads((OUT / "record.json").read_text())
    report = {}
    total = 0
    nfiles = 0
    for r in release["files"]:
        p = OUT / r["key"]
        if p.suffix not in [".csv", ".json"]:
            continue
        data = p.read_bytes()
        assert (
            len(data) == r["size"]
            and "md5:" + hashlib.md5(data).hexdigest() == r["checksum"]
        )
        nfiles += 1
        if p.suffix != ".csv":
            continue
        with p.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        g = [x for x in rows if "Corvus corone" in x["scientific_name"].split("|")]
        total += len(g)
        h = [
            x
            for x in g
            if x["label_status"] == "valid"
            and x["start_time"]
            and x["end_time"]
            and float(x["end_time"]) > float(x["start_time"])
        ]
        assert len(by(g, "label_quality")) == 1
        role = ("focal" if "xc_id" in g[0] else "ambient") + "_" + g[0]["label_quality"]
        for x in h:
            t = [
                s.split("#", 1)[1]
                for s in x["ebird#voc_type"].split("|")
                if s.startswith(("carcro#", "carcro1#"))
            ]
            x["tag"] = t[0] if t else "unassigned"
        report[role] = {
            "total": len(rows),
            "input": summary(g, refs),
            "valid": summary(h, refs),
            "types": {t: summary(k, refs) for t, k in by(h, "tag").items()},
        }
    assert nfiles == 6 and total == 478
    return {"checked_files": nfiles, "rows": total, "subsets": report}


def coverage(rows, meta):
    refs = by(rows, "ref")
    out = {"recordings": len(refs), "contributors": len(by(rows, "who"))}
    for key in ["alarm", "flight", "begging"]:
        g = [
            u[0]
            for k, u in refs.items()
            if key + " call" in [s.strip().lower() for s in meta[k]["type"].split(",")]
        ]
        out[key] = {
            "recordings": len(g),
            "recordists": len(by(g, "who")),
            "max_by_person": max(Counter(r["who"] for r in g).values(), default=0),
            "marked_seen": sum(meta[v["ref"]]["animal-seen"] == "yes" for v in g),
        }
    return out


def run():
    rows = json.loads(
        (OUT.with_name("0270-check-clock-alternatives") / "audited.json").read_text()
    )
    d = species()
    refs = {
        k for k in d if (DATA / "species/carrion-crow/audio" / (k + ".mp3")).is_file()
    }
    out = {
        "extra_annotations": audit(refs),
        "linked": {
            k: coverage([r for r in rows if r[k]], d) for k in ["strict", "usable"]
        },
    }
    save(HERE / "results.json", out)
    print(out)


if __name__ == "__main__":
    run()
