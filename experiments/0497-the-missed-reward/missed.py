import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0496-an-exception-overnight"))
import rule_return as ex  # isort: skip
from collections import defaultdict
from itertools import combinations

import numpy as np

rl = ex.rl
fv = ex.fv


def crosscheck(r):
    """Independently read the dated trial rows, without the day-label directory."""
    import csv
    import io
    from datetime import datetime

    assert r.code == 5 and r.goal == "DC"
    phases = {q.day: label for label in rl.LABELS for q in r.rows(label)}
    tables = defaultdict(list)
    with rl.ll.archive() as z:
        prefix = rl.ll.member(z, "data/confusion/")
        subjects = sorted(
            {
                k.split("/")[5]
                for k in z.namelist()
                if k.startswith(prefix) and k.endswith("_trialdata.csv")
            }
        )
        subject = subjects[4]
        for k in z.namelist():
            if not k.startswith(prefix) or not k.endswith("_trialdata.csv"):
                continue
            name = Path(k)
            if (
                name.parent.name not in {d.strftime("%d%m%y") for d in phases}
                or name.parent.parent.name != subject
            ):
                continue
            assert name.name.startswith(subject + "_")
            for row in csv.DictReader(io.StringIO(z.read(k).decode())):
                stamp = datetime.fromisoformat(row["time"])
                tables[phases[stamp.date()]].append((stamp, row))
    files = defaultdict(dict)
    counts = {}
    for label in rl.LABELS:
        rows = tables[label]
        assert len(rows) > 0
        for j, ((t, q), event) in enumerate(zip(rows, r.rows(label), strict=True), 1):
            assert t == event.time and int(q["index"]) == j and q["session"] == "1"
            item = Path(q["stimulus_name"])
            assert item.stem == event.stem and item.parents[1].name == event.box
            assert (q["response"] == "True") == event.interrupt and (q["reward"] == "True") == event.food
            positive = item.name.startswith("DC_")
            pay = q["condition_name"] == "Rewarded"
            assert positive == event.trained and (item.parent.name == "reward") == pay == event.target
            if label != "confusing":
                assert positive == pay
            if positive:
                assert files[label].setdefault(item.name, pay) == pay
        counts[label] = len(rows)
    assert set(files["learning"]) == {k for k, v in files["confusing"].items() if v}
    assert files["learning"].keys() <= files["control"].keys()
    assert files["confusing"].keys() == files["return-to-normal"].keys()
    assert len(files["learning"]) == 40 and len(files["confusing"]) == 80
    assert len({q.box for q in r.all}) == 1
    before = r.rows("confusing")
    after = r.rows("return-to-normal")
    assert not any(before[-1].time < q.time < after[0].time for q in r.all)
    elapsed = (after[0].time - before[-1].time).total_seconds()
    return {
        "record_counts": counts,
        "verified_dc_filenames": 80,
        "one_box": True,
        "between_seconds": elapsed,
    }


def stats(rows):
    rt = [q.rt / 1e6 for q in rows if q.interrupt]
    return {
        "n": len(rows),
        "interrupt": len(rt),
        "rewards": sum(q.food for q in rows),
        "min_median_max_seconds": np.quantile(rt, [0, 0.5, 1]).tolist() if rt else None,
    }


def trajectory(rows):
    summary = stats(rows)
    summary["tens"] = [sum(q.interrupt for q in rows[i : i + 10]) for i in range(0, len(rows), 10)]
    summary["first_file"] = stats(ex.first(rows))
    summary["first_voice"] = stats(ex.first(rows, "caller"))
    return summary


def paired(a, b):
    assert set(a) == set(b)
    m = np.zeros((2, 2), int)
    for k, event in a.items():
        m[event.interrupt, b[k].interrupt] += 1
    return {"wait_interrupt": m.tolist(), "delta": (int(m[0, 1]) - int(m[1, 0])) / len(a)}


def compare(r):
    initial = r.rows("confusing", True)
    before = r.rows("confusing")
    back = r.rows("return-to-normal")

    def get(rows):
        return {q.stem: q for q in rows if q.trained}

    lookup = {
        "first_ever": get(reversed(initial)),
        "first": get(reversed(before)),
        "last": get(before),
        "return_first": get(reversed(back)),
        "return_last": get(back),
    }
    assert all(
        lookup["return_first"].keys() & lookup["last"].keys() <= t.keys() for t in lookup.values()
    )
    shared = lookup["return_first"].keys() & lookup["last"].keys()
    by_voice = defaultdict(list)
    for k in sorted(shared):
        by_voice[lookup["last"][k].caller].append(k)

    def summarize(keys):
        v = {stage: {k: d[k] for k in keys} for stage, d in lookup.items()}
        pairs = {stage: paired(v[stage], v["return_first"]) for stage in ("first_ever", "first", "last")}
        return {
            "count": len(keys),
            "errors": {stage: sum(e.interrupt for e in t.values()) for stage, t in v.items()},
            "paired": pairs,
        }

    voices = []
    pools = {}
    for change, label in ((True, "exception"), (False, "stable")):
        items = {k for k in shared if lookup["last"][k].changed == change}
        if not items:
            continue
        pool = summarize(sorted(items))
        for voice, keys in sorted(by_voice.items()):
            if keys[0] not in items:
                continue
            assert set(keys) <= items
            voices.append({"label": label, "unknown": voice.startswith("Unknown"), **summarize(keys)})
        pools[label] = pool
    ordered = [v["paired"]["first_ever"]["delta"] for v in voices]
    n = sum(v["label"] == "exception" for v in voices)
    diff = lambda u: float(np.mean(u[:n]) - np.mean(u[n:]))
    delta = diff(ordered)
    all_d = []
    for choice in combinations(range(len(ordered)), n):
        u = [ordered[i] for i in choice] + [v for i, v in enumerate(ordered) if i not in choice]
        all_d.append(diff(u))
    return {
        "id": r.code,
        "pools": pools,
        "voices": voices,
        "delta": delta,
        "as_large": [sum(v >= delta - 1e-10 for v in all_d), len(all_d)],
    }


def feedback(rows):
    """A wait with a logged reward is the observable positive update."""
    positions = defaultdict(list)
    qnext = []
    by_voice = []
    for i, q in enumerate(rows):
        positions[q.stem].append(i)
        if q.food:
            nxt = next((b for b in rows[i + 1 :] if b.stem == q.stem), None)
            other = next((b for b in rows[i + 1 :] if b.caller == q.caller and b.stem != q.stem), None)
            if nxt:
                qnext.append(nxt)
            if other:
                by_voice.append(other)
    got = [v for v in positions.values() if any(rows[i].food for i in v)]
    return {
        "files": len(positions),
        "ever_rewarded": len(got),
        "next_same_file": stats(qnext),
        "next_same_voice_different_file": stats(by_voice),
        "rewarded_positions": [i + 1 for i, q in enumerate(rows) if q.food],
    }


def individual(r):
    before = r.rows("confusing")
    after = r.rows("return-to-normal")
    changed = {q.stem for q in before if q.changed}
    cells = {}
    for action, name in ((True, "exception"), (False, "stable")):

        def pool(h, action=action):
            return [q for q in h if q.trained and (q.stem in changed) == action]

        new = pool(after)
        controls = [q for q in r.rows("control", True) if q.trained and r.new(q) == action]
        assert not any(q.stem in changed for q in controls)
        cells[name] = {
            "control": trajectory(controls),
            "reversal": trajectory(pool(before)),
            "return": trajectory(new),
            "feedback": feedback(new),
            "return_per_voice": [
                stats([q for q in new if q.caller == v]) for v in sorted({t.caller for t in new})
            ],
        }
    first = [q for q in ex.first(after) if q.trained]
    all_rows = [q for q in after if q.trained]
    close = {}
    for desc, h in (("first", first), ("all", all_rows)):
        close[desc] = {
            str(gap): ex.table(ex.matched(h, after, changed, gap), changed)["interrupt"]
            for gap in [1, 3, 10, 20]
        }
    return {
        "groups": cells,
        "close": close,
        "all_return": stats(after),
        "return_dc": stats(all_rows),
        "added_te_reversal": stats([q for q in before if not q.trained and q.changed]),
    }


def main():
    records, _, _ = rl.read()
    r = records[4]
    result = {
        "checks": crosscheck(r),
        "listener_5": individual(r),
        "paired": [compare(t) for t in records],
    }
    (HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
    return result
