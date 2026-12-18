"""Recover every response lag directly from starts without the enrollment parser."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0415-which-bird-is-listening"),
    str(HERE.parent / "0402-same-call"),
]
import listener_id as lid  # isort: skip
import repetition as rep  # isort: skip

import io
import json
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace

import numpy as np

a = lid.audit


def raw(k, path):
    ids, (_, t, s, g) = a.timeline(path, k)
    event = {"t": t, "side": s, "segment": g}
    out = {}
    for r in range(2):
        w = rep.responses(event, np.flatnonzero(s != r))
        out[ids[r]] = {"main": w["delay"][w["use"] & w["answered"]], "n": int(w["use"].sum())}
    return k, out


def side_map():
    with zipfile.ZipFile(a.c.EVENTS) as z:
        w = a.c.sheets(io.BytesIO(z.read("processed_data/Natural_SideMap.xlsx")))["Natural_SideMap"][1:]
    _, keys = a.sd.book()
    result = {}
    for r in w:
        k = int(r["A"])
        if k > 40 or k == 7:
            continue
        assert r["C"] in ("Left", "Right") and keys[k][0 if r["C"] == "Left" else 1] == r["B"]
        result[k, r["B"]] = r["C"]
    assert len(result) == 78
    return result


def narrow(queries, ref, indices):
    new = [replace(x, person=indices.index(x.person)) for x in queries if x.person in indices]
    return lid.assess(new, lid.distances([ref[i] for i in indices], new, "main"), test=True)


def audit(rows, stage):
    ref, q = lid.enroll(rows)
    with zipfile.ZipFile(a.c.EVENTS) as z:
        items = a.c.members(z) + [p for p in z.namelist() if "/call_latencies_channelswapped_" in p]
    jobs = {int(Path(p).stem.split("_")[-1]): p for p in items}
    assert len(jobs) == 118
    design, _ = a.sd.book()
    people = sorted({who for _, p in design.values() for who in p})
    original = {(r.session, people[r.person]): r.data for r in rows}
    confirmed = set()
    mismatch = []
    total = 0
    with ProcessPoolExecutor(4) as pool:
        records = [pool.submit(raw, k, p) for k, p in sorted(jobs.items())]
        for i, job in enumerate(as_completed(records)):
            k, info = job.result()
            for name, z in info.items():
                if k in design:
                    if (k, name) not in original:
                        assert k >= 1000
                        continue
                    saved = original[k, name]
                    assert saved["n"] == z["n"]
                    np.testing.assert_array_equal(saved["main"], z["main"])
                    confirmed.add((k, name))
                    total += len(z["main"])
                else:
                    mismatch.append(lid.Row(k, "swap", people.index(name), z, 0))
            stage.update(i + 1, len(jobs))
    assert confirmed == set(original) and len(confirmed) == 144
    mismatch.sort(key=lambda r: (r.session, r.person))
    late = [x for x in q if x.mode == "live"]
    assert sorted(r.person for r in mismatch) == sorted(r.person for r in late)
    sides = side_map()
    checks = {}
    passive = [x for x in q if x.mode in lid.PASSIVE]
    for where in ("Left", "Right"):
        b = defaultdict(list)
        for r in rows:
            if r.session <= 26 and sides.get((r.session, people[r.person])) == where:
                b[r.person].append(r.data)
        refs = {k: lid.pool(d) for k, d in b.items()}
        checks[where] = narrow(passive, refs, sorted(b))
    early = {frozenset(p) for k, (_, p) in design.items() if k <= 26}
    novel = [r for r in late if frozenset(design[r.session][1]) not in early]
    return {
        "verified": len(confirmed),
        "replies": total,
        "side": checks,
        "new_pairs": lid.assess(novel, lid.distances(ref, novel, "main"), test=True),
        "later": lid.assess(late, lid.distances(ref, late, "main"), test=True),
        "mismatch": lid.assess(mismatch, lid.distances(ref, mismatch, "main"), test=True, details=True),
    }


if __name__ == "__main__":
    progress = a.c.Run("0416 Independent reply alignment", ["load", "compare"])
    with progress.stage("load") as stage:
        recorded = lid.read()
        stage.update(1, 1)
    with progress.stage("compare") as stage:
        results = audit(recorded, stage)
    (HERE / "audit.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    print(results["verified"], results["replies"], results["side"])
    for k in ("new_pairs", "later", "mismatch"):
        print(k, results[k]["queries"], results[k]["wins"], results[k]["p"])
