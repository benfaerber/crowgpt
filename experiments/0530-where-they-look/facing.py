import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0524-whose-voice-overlaps"))
import collisions as co  # isort: skip
import numpy as np

Run = co.Run

sys.path.insert(0, str(HERE.parent / "0529-watching-a-quiet-movie"))
import motion_scores as ms  # isort: skip
from collections import defaultdict
from itertools import product


def cosines(u, v):
    den = np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1)
    return np.divide((u * v).sum(-1), den, out=np.zeros_like(den), where=den > 1.0e-8)


def directions(x, caller, prev):
    head = x[:, :, 1, :].astype(float)
    face = x[:, :, 0, :] - head
    toward = head - head[:, [caller]]
    length = np.linalg.norm(toward, axis=2)
    forward = cosines(face[:, [caller]], toward)
    other = cosines(face, -toward)
    xy = cosines(face[:, [caller], :2], toward[:, :, :2])
    motion = np.linalg.norm(head[-1] - head[0], axis=1)
    speed = np.mean(np.linalg.norm(np.diff(head, axis=0), axis=2), axis=0)
    return {
        "face": np.median(forward, 0),
        "closer": -np.median(length, 0),
        "recipient_face": np.median(other, 0),
        "reciprocal": np.median(forward + other, 0),
        "side": -np.median(abs(forward), 0),
        "flat": np.median(xy, 0),
        "previous": np.arange(head.shape[1]) == prev,
        "moving": motion,
        "speed": speed,
        "approach": length[0] - length[-1],
    }


def eligible(a, b, min_gap=0.1, max_gap=0.8):
    marks = co.index(a, b)
    known = {co.ident(x): x for x in a}
    byid = {(r["experiment"], r["bird_name"]): r["vocalizer_idx"] for r in a + b}
    assert all(byid[r["experiment"], r["bird_name"]] == r["vocalizer_idx"] for r in a + b)
    for name, entries in sorted(marks.items()):
        times = sorted(entries, key=lambda x: (x[2], x[3], x[1]))
        for i, v in enumerate(times[:-1]):
            if v not in known:
                continue
            row = known[v]
            if co.maximum(row, marks) >= -0.01:
                continue
            after = times[i + 1]
            if after[1] == v[1]:
                continue
            if not min_gap <= after[2] - v[3] <= max_gap:
                continue
            if (i > 0 and times[i - 1][2] == v[2]) or (
                i + 2 < len(times) and times[i + 2][2] - after[2] <= 0.02
            ):
                continue
            g = row["experiment"]
            rec = byid.get((g, after[1]))
            if rec is None:
                continue
            prev = byid.get((g, times[i - 1][1]), -1) if i else -1
            # Clock used only to match within day. Seconds of day come from the recording stem.
            h, m, s = map(int, name.split("_")[2].split("-"))
            clock = h * 3600 + m * 60 + s + v[2]
            yield {
                "row": row,
                "g": g,
                "day": row["date"],
                "t": clock,
                "sender": row["vocalizer_idx"],
                "next": rec,
                "prev": prev,
                "file": name,
                "gap": after[2] - v[3],
            }


def fill(events, points):
    for r in events:
        p = points[r["row"]["id"]]
        r["scores"] = directions(p, r["sender"], r["prev"])
        r["candidates"] = list(range(p.shape[1]))


def match(events):
    bins = defaultdict(list)
    for i, r in enumerate(events):
        bins[r["day"], r["sender"]].append(i)
    pairs = []
    for v in bins.values():
        possibilities = []
        for j, i in enumerate(v):
            for k in v[:j]:
                a, b = events[k], events[i]
                if a["next"] == b["next"]:
                    continue
                possibilities.append((a["file"] != b["file"], abs(a["t"] - b["t"]), k, i))
        used = set()
        for _, _, k, i in sorted(possibilities):
            if k in used or i in used:
                continue
            pairs.append((k, i))
            used.update((i, k))
    return pairs


def assignment(u, v):
    a, b = u["next"], v["next"]
    assert a != b and u["sender"] == v["sender"] and u["g"] == v["g"] and u["day"] == v["day"]
    delta = {}
    for name, x in u["scores"].items():
        y = v["scores"][name]
        delta[name] = float(x[a]) - float(x[b]) + float(y[b]) - float(y[a])
    return delta


def singles(events, active):
    if not events:
        return {"n": 0}
    out = {"n": len(events)}
    for k in events[0]["scores"]:
        scores = []
        for r in events:
            foil = [
                j for j in r["candidates"] if j not in (r["next"], r["sender"]) and (r["g"], j) in active
            ]
            if not foil:
                continue
            v = r["scores"][k].astype(float)
            scores.append(co.rm.rates(v[r["next"]] - v[foil]))
        out[k] = float(np.mean(scores)) if scores else None
    return out


def pvalue(values):
    x = np.asarray(values) - 0.5
    flips = np.array(list(product([-1.0, 1.0], repeat=len(x))))
    return int(np.sum(flips @ x >= x.sum() - 1.0e-10)), len(flips)


def paired(records, full=False):
    if not records:
        return {"n": 0}
    sums = {}
    days = sorted({p[0]["day"] for p in records})
    for k in records[0][2]:
        x = np.array([v[k] for a, b, v in records])
        sums[k] = co.rm.rates(x)
    y = np.array([r["face"] for a, b, r in records])
    rates = [co.rm.rates(y[[p[0]["day"] == d for p in records]]) for d in days]
    x = {
        "n": len(y),
        "days": len(days),
        "wins": int(np.sum(y > 1.0e-10)),
        "ties": int(np.sum(abs(y) <= 1.0e-10)),
        "date_mean": float(np.mean(rates)),
        **sums,
    }
    if full:
        x.update(flips=pvalue(rates), daily=rates)
    return x


def report(events, a):
    allbirds = {(r["g"], j) for r in events for j in r["candidates"]}
    active = {(r["experiment"], r["vocalizer_idx"]) for r in a}
    pairs = [(events[i], events[j], assignment(events[i], events[j])) for i, j in match(events)]

    def gather(group):
        t = [r for r in events if r["g"] == group]
        q = [r for r in pairs if r[0]["g"] == group]
        return {
            "raw": singles(t, allbirds),
            "active": singles(t, active),
            "matched": paired(q),
            "initiators": [
                {
                    "channel": int(h),
                    "raw": singles([r for r in t if r["sender"] == h], allbirds),
                    "matched": paired([r for r in q if r[0]["sender"] == h]),
                }
                for h in sorted({r["sender"] for r in t})
            ],
        }

    stats = paired(pairs, True)
    out = {
        "raw": singles(events, allbirds),
        "active": singles(events, active),
        "main": stats,
        "cohorts": [gather(g) for g in sorted({r["experiment"] for r in a})],
        "same_file": paired([u for u in pairs if u[0]["file"] == u[1]["file"]]),
        "past_zero": paired([u for u in pairs if u[2]["previous"] == 0]),
        "close_distance": paired([u for u in pairs if abs(u[2]["closer"]) < 100]),
        "little_motion": paired([u for u in pairs if abs(u[2]["moving"]) < 10]),
        "passes": bool(stats["face"] >= 0.60 and stats["flips"][0] <= 0.05 * stats["flips"][1]),
    }
    return out


def main():
    job = Run("0530 Where they look", ["index", "compare"])
    with job.stage("index"):
        a, b = co.tables()
        z = list(eligible(a, b))
        fill(z, ms.tracks())
    with job.stage("compare"):
        out = report(z, a)
        (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
