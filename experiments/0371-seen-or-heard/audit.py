import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]

import csv
import hashlib
import io
import itertools
import json
import zipfile
from collections import Counter, defaultdict

import numpy as np
from rooks import DATA


def retrace():
    """Start with the zip. Do not rely on the first reader or model."""
    folder = DATA / "research" / "outside-stellers-jay-raptor-models"
    table = folder / "STJA_Data_anon.zip"
    assert (
        hashlib.sha256(table.read_bytes()).hexdigest()
        == "4cf1327eaa6ba78b751ed6ff8eca735b5c8bc66845b24aefca9b2138c104fa99"
    )
    with zipfile.ZipFile(table) as z:
        path = next(s for s in z.namelist() if s.startswith("STJA_acoustic"))
        rows = list(csv.DictReader(io.StringIO(z.read(path).decode())))
    x = defaultdict(lambda: defaultdict(list))
    for r in rows:
        key = r["House_code"], r["Replicate"], r["Year"], r["Cue"], r["State"], r["Field_Season"]
        x[key][r["Stimuli"]].append((r["Playback"], float(r["Wah_Total"]), float(r["Wek_Total"])))
    test = {k[0] for k in x if k[3] == "V"}
    a = []
    b = defaultdict(list)
    # Different stimulus ordering from the first analysis.
    for key, block in x.items():
        if not {"TOSO", "SSHA", "NOPO", "NOGO"} <= set(block):
            continue
        v = []
        for name in ("TOSO", "SSHA", "NOPO", "NOGO"):
            times = sorted(block[name])
            assert [t[0] for t in times] == ["Playback", "Post"]
            v.append([np.log(1 + j) for q in times for j in q[1:]])
        if key[3] == "V":
            b[key[0]].append(v)
        elif key[0] not in test:
            a.append((key[0], v))
    return a, b


def train(a):
    counts = Counter(k for k, v in a)
    rows = []
    y = []
    for key, block in a:
        scale = np.sqrt(len(counts) * counts[key] * 4)
        rows.append((np.array(block) - np.mean(block, 0)) / scale)
        y.extend(np.array([-0.75, 0.25, 0.25, 0.25]) / scale)
    m = np.vstack(rows)
    # Ridge through an augmented design, without explicitly standardizing.
    aug = np.vstack((m, np.diag(np.linalg.norm(m, axis=0) / 2)))
    beta = np.linalg.lstsq(aug, np.r_[y, 0.0, 0.0, 0.0, 0.0], rcond=None)[0]
    return beta


def compare(scores):
    marks = scores[:, :, None] - scores[:, None, :]
    hits = 2 * (marks > 1e-10).astype(int) + (np.abs(marks) < 1e-10)
    return ((hits.sum(1) - 1).mean(0) * 2).astype(int)


def main():
    train_set, test_set = retrace()
    coef = train(train_set)
    trace = []
    raw = Counter()
    for house in sorted(test_set, key=int):
        z = np.array(test_set[house]) @ coef
        trace.append(compare(z))
        for x in z:
            for d in x[1:] - x[0]:
                raw["tie" if abs(d) < 1e-10 else "win" if d > 0 else "loss"] += 1
    rows = np.array(trace)
    obs = rows[:, 0].sum()
    null = np.array([sum(t) for t in itertools.product(*trace)])
    prior = json.loads((HERE / "results.json").read_text())["raptor"]
    np.testing.assert_allclose(coef, np.ravel(prior["beta"]))
    np.testing.assert_allclose(rows[:, 0] / 12, prior["sites"])
    assert np.isclose(obs / 96, prior["mean"])
    assert int(np.sum(null >= obs)) == prior["high"] and len(null) == prior["out_of"]
    result = {
        "weights": coef.tolist(),
        "wins": dict(raw),
        "recomputed_high": int(np.sum(null >= obs)),
        "recomputed_total": len(null),
        "recomputed_score": float(obs / 96),
        "control_scores_by_site": (rows / 12).tolist(),
    }
    (HERE / "audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(dict(raw), result["recomputed_score"], result["recomputed_high"])


if __name__ == "__main__":
    main()
