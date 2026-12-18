import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0494-did-they-hear-it-before"))
import rule_log as rl  # isort: skip

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime

import numpy as np

ll = rl.ll
Run = rl.Run


@dataclass(frozen=True)
class Wait:
    listener: int
    session: int
    position: int
    file: str
    call: str
    voice: str
    phase: str
    kind: str
    interval: float | None
    part: int
    previous: str


def read():
    out = defaultdict(lambda: defaultdict(dict))
    with ll.archive() as source:
        root = ll.member(source, "data/confusion/")
        for item in sorted(source.namelist()):
            if not item.startswith(root) or not item.endswith("_trialdata.csv"):
                continue
            _, _, bird, label, *tail = item[len(root) :].split("/")
            if not tail[-1].startswith(bird + "_"):
                continue
            group = "selected" if label == "day_labels" else "dated"
            for r in ll.table(source, item):
                when = datetime.fromisoformat(r["time"])
                assert when not in out[group][bird]
                out[group][bird][when] = r
    assert out["selected"].keys() == out["dated"].keys()
    union = {}
    for b, d in out["dated"].items():
        union[b] = {**d, **out["selected"][b]}
        assert all(union[b][k] == v for k, v in d.items())
    out["union"] = union
    return out


def code(r):
    assert r["response"] in ("True", "False") and r["reward"] in ("True", "False")
    target = r["condition_name"] == "Rewarded"
    peck = r["response"] == "True"
    paid = r["reward"] == "True"
    assert (r["correct"] == "True") == (target != peck)
    assert not paid or (target and not peck)
    return "stop" if peck else "foil" if not target else "flag" if paid else "no_flag"


def identity(when, r):
    stimulus = Path(r["stimulus_name"])
    return when.date(), stimulus.parents[1].name, stimulus.parents[2].name


def waits(logs):
    sessions = []
    for i, b in enumerate(sorted(logs), 1):
        prev = None
        for stamp, r in sorted(logs[b].items()):
            current = identity(stamp, r)
            if current != prev:
                sessions.append([])
                prev = current
            sessions[-1].append((i, stamp, r))
    obs = []
    for j, session in enumerate(sessions):
        previous = "start"
        for k, (i, t, r) in enumerate(session):
            status = code(r)
            if status != "stop":
                interval = (session[k + 1][1] - t).total_seconds() if k + 1 < len(session) else None
                assert interval is None or interval > 0
                name = Path(r["stimulus_name"])
                c, _, _, v, *extra = name.stem.split("_")
                obs.append(
                    Wait(
                        i,
                        j,
                        k,
                        name.stem,
                        c.upper(),
                        v if extra else "",
                        name.parents[2].name,
                        status,
                        interval,
                        4 * k // len(session),
                        previous,
                    )
                )
            previous = status
    return obs, len(sessions)


def distribution(v):
    a = np.array(v)
    if not len(a):
        return {"n": 0}
    return {
        "n": len(a),
        "quantiles": np.quantile(a, [0, 0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99, 1]).tolist(),
        "at_most_16": int((a <= 16).sum()),
        "at_most_17": int((a <= 17).sum()),
        "over_60": int((a > 60).sum()),
    }


def pairs(rows, variant, unique=False, bounded=False):
    def group(x):
        return (x.listener, x.session) + (
            (x.file,) if variant == "file" else (x.call, x.voice) if variant == "voice" else ()
        )

    other = "foil" if variant == "foil" else "flag"
    bins = defaultdict(list)
    seq = [
        x
        for x in rows
        if x.interval and (not bounded or x.interval <= 60) and (x.voice or variant != "voice")
    ]
    for x in seq:
        if x.kind == other:
            bins[group(x)].append(x)
    candidates = []
    for x in seq:
        if x.kind == "no_flag":
            for y in bins[group(x)]:
                candidates.append(
                    (abs(x.position - y.position), x.session, x.position, y.position, x, y)
                )
    used = set()
    out = []
    for *_, x, y in sorted(candidates):
        if x not in used and (not unique or y not in used):
            used.update([x, y])
            out.append((x, y))
    return out


def paired_score(w):
    if not w:
        return {"n": 0}
    v = np.array([[x.interval, y.interval] for x, y in w])
    ids = np.array([x.listener for x, y in w])
    d = v[:, 1] - v[:, 0]
    return {
        "n": len(v),
        "distinct_controls": len({y for x, y in w}),
        "shorter": int((d > 0).sum()),
        "ties": int((d == 0).sum()),
        "median": np.median(v, axis=0).tolist(),
        "diff": float(np.median(d)),
        "by_listener": [
            {
                "id": int(i),
                "n": int((i == ids).sum()),
                "diff": float(np.median(d[ids == i])),
                "shorter": int((d[ids == i] > 0).sum()),
            }
            for i in np.unique(ids)
        ],
    }


def patterns(obs, col):
    rows = defaultdict(Counter)
    for x in obs:
        rows[getattr(x, col)][x.kind] += 1
    return {str(k): [v["no_flag"], v["no_flag"] + v["flag"]] for k, v in sorted(rows.items())}


def report(log):
    obs, sessions = waits(log)
    cnt = Counter(x.kind for x in obs)
    counts = {
        k: distribution([x.interval for x in obs if x.kind == k and x.interval is not None]) for k in cnt
    }
    out = {
        "starts": sum(map(len, log.values())),
        "sessions": sessions,
        "counts": dict(cnt),
        "delay": counts,
    }
    for attr in ("listener", "phase", "part", "previous"):
        out[attr] = patterns(obs, attr)
    for v in ("file", "voice", "foil"):
        for key, unique, bounded in (
            ("", False, False),
            ("_unique", True, False),
            ("_short", True, True),
        ):
            out[v + key] = paired_score(pairs(obs, v, unique, bounded))
    hist = defaultdict(list)
    for x in obs:
        if x.kind != "foil":
            hist[x.session].append(int(x.kind == "no_flag"))
    n = np.zeros((2, 2), dtype=int)
    for a in hist.values():
        np.add.at(n, (a[:-1], a[1:]), 1)
    out["successive_eligible"] = n.tolist()
    return out


def main():
    job = Run("0507 Eligible waits without a flag", ["parse", "match", "check"])
    with job.stage("parse"):
        sources = read()
    with job.stage("match") as st:
        out = {}
        for i, k in enumerate(("selected", "dated", "union")):
            out[k] = report(sources[k])
            st.update(i + 1, 3)
    with job.stage("check"):
        records, _, _ = rl.read()
        assert (
            out["union"]["counts"]["no_flag"]
            == sum(q.target and not q.interrupt and not q.food for r in records for q in r.all)
            == 466
        )
        assert [out[k]["starts"] for k in ("selected", "dated", "union")] == [25445, 35330, 35971]
        (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
        return out
