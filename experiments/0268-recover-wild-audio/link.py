"""Pair exported files to catalog originals using the clock alone."""

import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import soundfile as sf

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data"))
OUT = DATA / "experiments" / HERE.name
IMPORT = OUT.with_name("0260-cued-and-natural-timing")
ARCHIVE = DATA / "species/carrion-crow/audio"
EPOCH = dt.datetime(1980, 1, 1, tzinfo=dt.timezone.utc)  # noqa: UP017 (Python 3.10)
TZ = ZoneInfo("Europe/Berlin")
sys.path.insert(0, str(HERE.parent / "0236-marked-american-crows"))
from marked import by, save


def stamp(day, at, guess=False):
    try:
        date = dt.date.fromisoformat(day)
    except (ValueError, TypeError):
        return None
    m = re.fullmatch(r"0?(\d{1,2})[:.](\d\d)(?:am)?", at.strip())
    if m:
        time = dt.time(int(m[1]), int(m[2]))
    elif guess and at.strip() == "?":
        time = dt.time()
    else:
        return None
    return (dt.datetime.combine(date, time, tzinfo=TZ) - EPOCH).total_seconds()


def signatures():
    p = OUT / "supplement.txt"
    assert (
        hashlib.sha256(p.read_bytes()).hexdigest()
        == "4042f315afc0ae29276802132180cb1ef56809e815d73bdd2332354f785ad6d8"
    )
    refs = sorted(set(re.findall(r"\d+", p.read_text().splitlines()[7])))
    assert len(refs) == 354
    return refs


def catalog():
    ids = signatures()
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    records = db.execute(
        """select source_ref,date,recordist,raw from recordings
    where source='xeno_canto' and slug='carrion-crow' and source_ref in ("""
        + ",".join("?" for _ in ids)
        + ") order by source_ref",
        ids,
    )
    out = []
    for ref, date, person, raw in records:
        path = ARCHIVE / f"{ref}.mp3"
        if not path.is_file():
            continue
        at = json.loads(raw)["time"]
        assert person and at
        who = hashlib.sha256(" ".join(person.casefold().split()).encode()).hexdigest()[
            :16
        ]
        out.append(
            {
                "ref": ref,
                "date": date,
                "who": who,
                "at": at,
                "end": stamp(date, at),
                "length": sf.info(path).duration,
                "catalog_length": json.loads(raw)["length"],
            }
        )
    db.close()
    people = sorted({r["who"] for r in out})
    assert len({r["ref"] for r in out}) == len(out)
    for r in out:
        r["dev"] = people.index(r["who"]) < len(people) // 4
    return out


def annotations():
    g = json.loads((IMPORT / "wild.json").read_text())
    assert len(g) == 3147
    return [dict(r, row=j) for j, r in enumerate(g, 2) if r["collection"] == 0]


def link(rows, records, allow=1.0, guess=False):
    for file, events in by(rows, "file").items():
        ev = sorted(events, key=lambda x: x["ms"])
        first = ev[0]["ms"] / 1000
        last = ev[-1]["ms"] / 1000 + ev[-1]["dur"]
        assert len(by(ev, "bird")) == 1
        options = []
        for r in records:
            end = r["end"] if not guess else stamp(r["date"], r["at"], True)
            if end is None:
                continue
            start = end - r["length"]
            if start - allow <= first and last <= end + allow:
                options.append((r, start))
        x = {
            "file": file,
            "block": ev[0]["bird"],
            "candidates": [r["ref"] for r, _ in options],
            "events": ev,
        }
        if len(options) == 1:
            r, start = options[0]
            x.update({k: r[k] for k in ("ref", "who", "length", "dev")})
            x["events"] = [dict(v, t=round(v["ms"] / 1000 - start, 6)) for v in ev]
        yield x


def counts(files):
    allrows = [v for x in files for v in x["events"]]
    return {
        "files": len(files),
        "calls": len(allrows),
        "blocks": len(by(allrows, "bird")),
        "sequences": len(by(allrows, "seq")),
        "originals": len({x["ref"] for x in files if "ref" in x}),
        "recordists": len({x["who"] for x in files if "who" in x}),
    }


def run():
    cat = catalog()
    rows = annotations()
    files = list(link(rows, cat))
    groups = {"all": counts(files)}
    for n, name in enumerate(["no_clock_candidate", "unique", "ambiguous"]):
        groups[name] = counts([f for f in files if min(2, len(f["candidates"])) == n])
    for dev, key in [(True, "dev"), (False, "validation")]:
        groups[key] = counts([x for x in files if x.get("dev") == dev])
    stats = {
        "listed": len(signatures()),
        "local": len(cat),
        "clock": sum(x["end"] is not None for x in cat),
        "contributors": len(by(cat, "who")),
        "groups": groups,
    }
    save(OUT / "catalog.json", cat)
    save(OUT / "files.json", files)
    save(OUT / "coverage.json", stats)
    print(json.dumps(stats, indent=2))
    return files


if __name__ == "__main__":
    run()
