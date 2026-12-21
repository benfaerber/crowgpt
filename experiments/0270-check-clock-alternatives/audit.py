"""All same-date candidates, including catalog-only competitors."""

import datetime as dt
import hashlib
import json
import re
import sqlite3
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0268-recover-wild-audio"))
from boundaries import Run, envelope
from link import ARCHIVE, DATA, annotations, by, counts, link, save, signatures, stamp
from link import OUT as PRIOR

# isort: split
sys.path.insert(0, str(HERE.parent / "0268-recover-wild-audio"))
from run import register, summarize

OUT = DATA / "experiments" / HERE.name


def expanded():
    refs = set(signatures())
    dates = {
        str(dt.date.fromordinal(v["date"] + d))
        for v in annotations()
        for d in [-1, 0, 1]
    }
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    q = db.execute("""select source_ref,date,recordist,raw,duration_seconds from recordings
    where source='xeno_canto' and slug='carrion-crow' order by source_ref""")
    rows = []
    for ref, day, person, raw, length in q:
        if day not in dates:
            continue
        path = ARCHIVE / (ref + ".mp3")
        time = json.loads(raw)["time"]
        who = hashlib.sha256(
            " ".join((person or "").casefold().split()).encode()
        ).hexdigest()[:16]
        header = sf.info(path).duration if path.exists() else (length or 0) + 1
        try:
            t = stamp(day, time)
        except ValueError:
            t = None
        fallback = not re.fullmatch(r"\d{1,2}:\d\d", time.strip())
        for end in dict.fromkeys([t, stamp(day, "00:00") if fallback else None]):
            if end is None:
                continue
            rows.append(
                {
                    "ref": ref,
                    "end": end,
                    "length": header,
                    "who": who,
                    "dev": None,
                    "listed": ref in refs,
                    "local": path.exists(),
                    "midnight": end != t,
                }
            )
    db.close()
    return rows


def inventory():
    catalog = expanded()
    tables = by(catalog, "ref")
    old = json.loads((PRIOR / "aligned.json").read_text())
    earlier = {f["file"]: f for f in old}
    files = list(link(annotations(), catalog))
    for f in files:
        if f["file"] in earlier:
            assert earlier[f["file"]]["ref"] in f["candidates"]
        if "ref" not in f:
            continue
        entries = tables[f["ref"]]
        ev = f["events"][0]
        start = ev["ms"] / 1000 - ev["t"]
        (c,) = [r for r in entries if abs(r["end"] - r["length"] - start) < 1e-4]
        for k in ["local", "listed", "midnight"]:
            f[k] = c[k]
    extras = [f for f in files if f["file"] not in earlier]
    added = [f for f in extras if f.get("local")]
    conflict = {f["file"] for f in files if len(f["candidates"]) > 1}
    summary = {
        "nearby_catalog_entries": len(tables),
        "earlier": counts(old),
        "earlier_competitor": counts([x for x in old if x["file"] in conflict]),
        "earlier_conservative_competitor": counts(
            [x for x in old if x["conservative"] and x["file"] in conflict]
        ),
        "extra": counts(extras),
        "none": counts([x for x in extras if not x["candidates"]]),
        "ambiguous": counts([x for x in extras if x["file"] in conflict]),
        "unavailable": counts([x for x in extras if x.get("local") is False]),
        "added": counts(added),
        "inferred_midnight": counts([x for x in added if x["midnight"]]),
    }
    save(OUT / "inventory.json", files)
    return old, added, conflict, summary


def new_align(old, added):
    refs = sorted(by(old + added, "ref"))
    data = {}
    job = Run("0270 Wider catalog check", ["read", "match"])
    with ProcessPoolExecutor(max_workers=4) as pool:
        with job.stage("read") as st:
            for j, (ref, y) in enumerate(pool.map(envelope, refs), 1):
                data[ref] = y
                st.update(j, len(refs))
        with job.stage("match") as st:
            out = register(added, data, control_files=old)
            st.update(len(out), len(out))
    return out


def compare():
    old, added, conflict, summary = inventory()
    print(summary, flush=True)
    for row in old:
        row.update(
            competitor=row["file"] in conflict,
            listed=True,
            midnight=False,
            group="initial",
        )
    extra = new_align(old, added)
    for r in extra:
        r.update(
            group="listed_fallback" if r["listed"] else "unlisted", competitor=False
        )
    save(OUT / "candidates.json", old + extra)
    z = {"inventory": summary, "extra": summarize(extra)}
    for k, g in by(extra, "group").items():
        z[k] = summarize(g)
        print(k, z[k]["all"], z[k]["conservative"], z[k]["over_wrong"])
    save(OUT / "stats.json", z)


if __name__ == "__main__":
    compare()
