"""Compare fixed pulses in independent, prior, and concurrent crowd windows."""

import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0156-solo-and-exchange"))
from common import DATA, SCALE, contrast, interval, metrics, paired, scan

OUT = DATA / HERE.name


def gather():
    model = joblib.load(next(DATA.glob("0109*/count_head.joblib")))
    root = next(DATA.glob("0119*/windows"))
    jobs = defaultdict(list)
    for g, rid, who, t, x, y, z, bg in pickle.loads(
        (DATA / "0154-hearing-a-pause/features.pkl").read_bytes()
    ):
        if g in ("train", "test"):
            jobs[rid].append((g, who, t, x, y, z))
    stereo = {
        r["id"]: r
        for k in [0, 1]
        for r in json.loads(
            (DATA / "0151-stereo-entries" / f"split{k}.json").read_text()
        )["rows"]
    }
    result = []
    with scan.Run("0158 activity and stereo", ["join"]).stage("join") as stage:
        for i, (rid, rows) in enumerate(jobs.items(), 1):
            if i % 100 == 0 or i == len(jobs):
                stage.update(i, len(jobs))
            path = root / f"r{rid}.npz"
            if not path.exists() and rid not in stereo:
                continue
            windows = None
            if path.exists():
                with np.load(path) as f:
                    windows = (
                        f["start"],
                        model.predict_proba(f["embedding"])[:, 1],
                        f["american_crow"],
                        f["other"],
                    )
            for g, who, t, x, y, z in rows:
                ticks = np.array([t - x[8] - x[1], t - x[8], t])
                item = {
                    "rid": rid,
                    "who": who,
                    "split": g,
                    "time": t,
                    "values": metrics(z, ticks),
                    "quiet": int(y[0]),
                    "level": float(z[:, 1].mean()),
                    "ordinal": int(x[0]),
                    "pace": float(x[8]),
                    "snr": float(x[4]),
                }
                item["start"] = int(ticks[0])
                shape = z[:, 2:8].astype(float)
                item["latest"] = float(
                    (abs(shape[-1] - shape[:2].mean(0)) / SCALE).mean()
                )
                if windows is not None:
                    times, p, ac, other = windows
                    idx = np.searchsorted(times, ticks / 100 + 0.08, side="right") - 1
                    if (
                        min(idx) >= 0
                        and (times[idx] + 3 > ticks / 100 + 0.08).all()
                        and ac[idx].min() >= 0.25
                    ):
                        item["ac"] = float(ac[idx].min())
                        item["current"] = float(p[idx].max())
                        item["other"] = float(other[idx].max())
                        previous = np.flatnonzero(times + 3 <= ticks[0] / 100 + 1e-5)
                        following = np.flatnonzero(times >= t / 100 + 0.14)
                        for name, k in [
                            ("prior", previous[-1] if len(previous) else None),
                            ("following", following[0] if len(following) else None),
                        ]:
                            if k is not None and ac[k] >= 0.25:
                                item[name] = float(p[k])
                if rid in stereo:
                    streams = stereo[rid]["streams"]
                    sources = []
                    for u in ticks:
                        s = [
                            j
                            for j, stream in enumerate(streams)
                            if any(
                                a <= u + 9 < b and q >= -3.5 and 11 <= b - a <= 78
                                for a, b, _, h, q in stream["spans"]
                            )
                        ]
                        if len(s) == 1:
                            sources.append(s[0])
                    if len(sources) == 3:
                        kind = "switch"
                        if len(set(sources)) == 1:
                            extra = [
                                (a, b)
                                for a, b, _, h, q in streams[1 - sources[0]]["spans"]
                                if q >= -3.5 and 11 <= b - a <= 78
                            ]
                            kind = "far"
                            if any(
                                ticks[0] - 200 <= b and a <= t + 214 for a, b in extra
                            ):
                                kind = "near"
                            if any(ticks[0] <= b and a <= t + 14 for a, b in extra):
                                kind = "inside"
                        item["source"] = kind
                if "current" in item or "source" in item:
                    result.append(item)
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "observations.json").write_text(json.dumps(result))
    return result


def report(rows):
    out = contrast(rows)
    out["within_file"] = paired(rows, "rid")
    out["within_recordist"] = paired(rows)
    # Keep one contrast per recordist among contributors with repeated
    # conditions inside at least one file.
    cells = defaultdict(lambda: [[], []])
    for r in rows:
        cells[r["who"], r["rid"]][r["condition"]].append(r["values"][0])
    diffs = defaultdict(list)
    for (who, _), (a, b) in cells.items():
        if a and b:
            diffs[who].append(np.mean(b) - np.mean(a))
    out["within_clustered"] = {
        "n": len(diffs),
        "delta": interval([np.mean(v) for v in diffs.values()]),
    }
    return out


def main():
    rows = (
        gather()
        if "--extract" in sys.argv
        else json.loads((OUT / "observations.json").read_text())
    )
    out = {}
    for split in ["train", "test", "all"]:
        keep = [r for r in rows if split == "all" or r["split"] == split]
        for name, window, low in [
            ("current", "current", False),
            ("prior", "prior", False),
            ("following", "following", False),
            ("low_prior", "prior", True),
            ("low_following", "following", True),
        ]:
            sub = [
                r | {"condition": int(r[window] >= 0.924)}
                for r in keep
                if window in r
                and (not low or r["current"] < 0.583)
                and (r[window] < 0.583 or r[window] >= 0.924)
            ]
            out[split + "_" + name] = report(sub)
        for name, first, second in [
            ("switch", ["far", "near", "inside"], ["switch"]),
            ("near", ["far"], ["near"]),
            ("inside", ["far"], ["inside"]),
        ]:
            sub = [
                r | {"condition": int(r["source"] in second)}
                for r in keep
                if r.get("source") in first + second
            ]
            out[split + "_" + name] = report(sub)
    for key, d in out.items():
        print(
            key,
            d["rows"],
            np.round(d.get("delta", {}).get("shape", [0]), 3),
            d["within_clustered"],
        )
    (HERE / "archive.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
