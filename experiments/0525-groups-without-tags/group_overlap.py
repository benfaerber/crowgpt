import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0524-whose-voice-overlaps"))
import collisions as co  # isort: skip
import numpy as np

Run = co.Run


import soundfile as sf

sp = co.sp
SR = co.sr
PAD = round(0.010 * SR)
LIMIT = 0.06860433688553219


def clear(a, marks):
    return [r for r in a if co.maximum(r, marks) < -0.01]


def earliest(b, marks):
    # Build connected intervals from the complete marked time line.
    chosen = {co.ident(r): r for r in b if co.maximum(r, marks) >= 0.02}
    result = []
    for key in sorted(marks):
        end = -1
        taken = False
        for t in sorted(marks[key], key=lambda w: (w[2], w[3], w[1])):
            if t[2] >= end:
                taken = False
            end = max(end, t[3])
            if t in chosen and not taken:
                result.append(chosen[t])
                taken = True
    return result


def read_single(r):
    path = co.ROOT / r["audio_path"]
    x, hz = sf.read(path, dtype="float32")
    assert hz == SR and sf.info(path).subtype == "FLOAT"
    return x


def measure(x, row, marks):
    assert x.shape[1] == 5 and x.dtype == np.float32 and np.isfinite(x).all()
    length = row["event_offset_sec"] - row["event_onset_sec"]
    assert abs((length + 0.02) * SR - len(x)) < 4
    y = x[PAD:-PAD, :4].astype(float)
    if len(y) < 768:
        return None
    stats = sp.measures(y, SR, 512)
    scaled = y / np.maximum(1.0e-10, np.std(y, 0))[None, :]
    stats["normalize"] = sp.residual(sp.spectra(scaled, SR, 512))
    stats["duration"] = len(y) / SR
    n = co.maximum(row, marks)
    return {
        "id": row["id"],
        "n": len(y),
        "file": row["video_stem"],
        "day": row["date"],
        "group": row["experiment"],
        "speaker": row["vocalizer_idx"],
        "fraction": max(0, n) / length,
        "stats": stats,
    }


def control(r, q):
    def rank(y):
        return y["file"] != r["file"], y["day"] != r["day"], abs(np.log(y["n"] / r["n"])), y["id"]

    allowed = [y for y in q if 0.8 <= y["n"] / r["n"] <= 1.2]
    return min(allowed, key=rank) if allowed else None


def match(positive, singles):
    q = list(singles)
    pairs = []
    for r in positive:
        x = control(r, q)
        if x is not None:
            pairs.append((r, x))
            q.remove(x)
    return pairs


def paired(pairs):
    if not pairs:
        return {"n": 0}
    data = {"n": len(pairs)}
    for k in pairs[0][0]["stats"]:
        d = np.array([p["stats"][k] - q["stats"][k] for p, q in pairs])
        data[k] = float(round(len(d) * co.rm.rates(d), 4))
    return data


def unpaired(pos, neg):
    x = np.asarray([p["stats"]["residual"] for p in pos])
    y = np.asarray([q["stats"]["residual"] for q in neg])
    return {
        "n1": len(y),
        "n2": len(x),
        "true": int(sum(x > LIMIT)),
        "false": int(sum(y > LIMIT)),
        "auc": co.rm.rates((x[:, None] - y).ravel()) if len(x) and len(y) else None,
    }


def assess(pos, neg):
    pairs = match(pos, neg)
    a = paired(pairs)
    return {
        "primary": a,
        "unpaired": unpaired(pos, neg),
        "same_file": paired([(p, q) for p, q in pairs if p["file"] == q["file"]]),
        "same_day": paired([(p, q) for p, q in pairs if p["day"] == q["day"]]),
        "half_or_more": paired([(p, q) for p, q in pairs if p["fraction"] >= 0.5]),
        "less_than_half": paired([(p, q) for p, q in pairs if p["fraction"] < 0.5]),
        "same_speaker": paired([(p, q) for p, q in pairs if p["speaker"] == q["speaker"]]),
        "close_length": paired([(p, q) for p, q in pairs if abs(q["n"] / p["n"] - 1) < 0.03]),
        "by_day": [
            paired([(p, q) for p, q in pairs if p["day"] == day])
            for day in sorted({p["day"] for p in pos})
        ],
    }


def main():
    a, b = co.tables()
    marks = co.index(a, b)
    pos = earliest(b, marks)
    neg = clear(co.sample(a), marks)
    job = Run("0525 Groups without tags", ["positive", "single", "match"])
    scored = []
    with job.stage("positive") as st:
        audio = {r["id"]: r["audio"] for r in co.records("extra", ["id", "audio"])}
        for i, r in enumerate(pos, 1):
            v = measure(co.unpack(audio[r["id"]]).T, r, marks)
            if v is not None:
                scored.append(v)
            if i % 100 == 0 or i == len(pos):
                st.update(i, len(pos))
    singles = []
    with job.stage("single") as st:
        for i, r in enumerate(neg, 1):
            v = measure(read_single(r), r, marks)
            if v is not None:
                singles.append(v)
            if i % 100 == 0 or i == len(neg):
                st.update(i, len(neg))
    with job.stage("match"):
        results = []
        for k in sorted({r["experiment"] for r in a}):
            results.append(
                assess([v for v in scored if v["group"] == k], [v for v in singles if v["group"] == k])
            )
        ok = [p["primary"] for p in results if p["primary"]["n"] >= 30]
        payload = {
            "groups": results,
            "examples": [len(pos), len(neg)],
            "passes": len(ok) >= 2 and all(v["residual"] >= 0.70 * v["n"] for v in ok),
        }
        (HERE / "results.json").write_text(json.dumps(payload, allow_nan=False, indent=1) + "\n")
    return payload
