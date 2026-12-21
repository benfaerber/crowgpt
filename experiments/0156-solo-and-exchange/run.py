"""Compare the same bird and call count with and without a described exchange."""

import json
import pickle

import numpy as np
from common import DATA, HERE, METRICS, metrics, samples
from display import ROWS, F
from timing import marked

OUT = DATA / HERE.name


def recordings():
    anchors = {r["name"]: r for r in marked()}
    for bird, roles in json.loads((HERE / "roles.json").read_text()).items():
        for role, items in roles.items():
            for key in items:
                r = anchors[key]
                assert r["quality"] == "clear" and r["match"]
                notes = r["a"] if role == "opening" else items[key]
                if role == "opening":
                    assert notes[2] + 35 < r["b"]
                else:
                    assert r["gap"] > 6 and abs(notes[0] - r["b"]) <= 5
                yield ROWS[r["rid"]], bird, role, notes, key, r["gap"]
    src = {r["id"]: r for r in F.solo()}
    for r in pickle.loads((F.OUT / "features.pkl").read_bytes()):
        notes = [a for a, b in r["spans"]]
        if r["bird"] in F.PAIR and 3 <= len(notes) <= 5 and max(np.diff(notes)) <= 150:
            yield src[r["id"]], r["bird"], "solo", notes, None, None


def align(e, mark, cut):
    a = max(0, mark - 10)
    pk = mark + np.argmax(e[mark : mark + 30])
    crossings = np.flatnonzero(e[a:pk] < e[pk] - cut)
    if not len(crossings):
        return None
    return int(a + crossings[-1] + 1)


def extract():
    for r, bird, role, notes, key, gap in recordings():
        y = F.load(r)
        e = F.detect(F.power(y))[0]
        for cut in [12, 9, 15]:
            t = [align(e, a, cut) for a in notes[:3]]
            if None in t or max(abs(np.array(t) - notes[:3])) > 15:
                continue
            z = samples(y, t)
            yield {
                "bird": bird,
                "role": role,
                "n": len(notes),
                "rid": r["id"],
                "date": r["date"],
                "site": r["site"],
                "device": r["device"],
                "key": key,
                "gap": gap,
                "cut": cut,
                "t": t,
                "values": metrics(z, t),
                "level": float(z[:, 1].mean()),
            }


def match(rows, strict=False):
    for r in rows:
        if r["role"] == "solo":
            continue
        pool = [
            s
            for s in rows
            if s["role"] == "solo" and s["bird"] == r["bird"] and s["n"] == r["n"]
        ]
        precise = [
            s for s in pool if s["site"] == r["site"] and r["device"] == s["device"]
        ]
        if strict or len(precise) >= 2:
            pool = precise
        if pool:
            yield r, pool


def summarize(pairs):
    if not pairs:
        return {"n": 0}
    dates = sorted({r["date"] for a, b in pairs for r in [a, *b]})
    events = sorted({r["date"] for r, b in pairs})
    a = np.array([r["values"] for r, b in pairs])
    b = np.array([np.mean([s["values"] for s in ctrl], 0) for r, ctrl in pairs])
    # Same exponential weight for every appearance of a calendar date,
    # including repeated use of the same solo controls.
    w = np.random.default_rng(156).exponential(size=(5000, len(dates)))
    total = np.zeros((len(w), len(METRICS)))
    denom = np.zeros(len(w))
    for r, ctrl in pairs:
        u = w[:, dates.index(r["date"])]
        v = w[:, [dates.index(s["date"]) for s in ctrl]]
        ref = v @ np.array([s["values"] for s in ctrl]) / v.sum(1, keepdims=True)
        total += u[:, None] * (r["values"] - ref)
        denom += u
    boot = total / denom[:, None]
    return {
        "n": len(a),
        "dates": len(events),
        "files": len({r["rid"] for r, b in pairs}),
        "controls": len({s["rid"] for r, b in pairs for s in b}),
        "exchange": a.mean(0).tolist(),
        "solo": b.mean(0).tolist(),
        "higher": int(sum(a[:, 0] > b[:, 0])),
        "delta": {
            m: [float(x), *np.quantile(s, [0.025, 0.975]).tolist()]
            for m, x, s in zip(METRICS, (a - b).mean(0), boot.T)
        },
    }


def main():
    rows = list(extract())
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "trains.json").write_text(json.dumps(rows))
    main = [r for r in rows if r["cut"] == 12]
    matched = list(match(main))
    out = {
        "all": summarize(matched),
        "same_site_device": summarize(list(match(main, True))),
    }
    for tag, field in [
        ("opening", "role"),
        ("reply", "role"),
        ("Necklace", "bird"),
        ("Half Dome", "bird"),
    ]:
        out[tag] = summarize([(a, b) for a, b in matched if a[field] == tag])
    for cut in [9, 15]:
        out[str(cut)] = summarize(list(match([r for r in rows if r["cut"] == cut])))
    out["close"] = summarize([(a, b) for a, b in matched if a["gap"] <= 200])
    out["longer"] = summarize([(a, b) for a, b in matched if a["gap"] > 200])
    for name, pool in [
        ("combined", matched),
        ("replies", [(a, b) for a, b in matched if a["role"] == "reply"]),
    ]:
        out[name + "_excluding37"] = summarize(
            [(a, b) for a, b in pool if a["key"] != "37"]
        )
        d = [
            summarize([(a, b) for a, b in pool if a["rid"] != rid])["delta"]["shape"][0]
            for rid in {r["rid"] for r, _ in pool}
        ]
        out[name + "_excluding37"]["leave_one_file_range"] = [min(d), max(d)]
    print("retained", [(a["key"], a["role"], len(b)) for a, b in matched])
    for k, r in out.items():
        print(k, r.get("n"), r.get("delta", {}).get("shape"))
    (HERE / "results.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
