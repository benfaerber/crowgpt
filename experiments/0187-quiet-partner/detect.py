"""Look for softer replies without supplying turn boundaries."""

import sys
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0183-hard-exchanges"))
from exchange import ROWS, F, both, dataset, metric, save, score


def train_gate(train, feat):
    samples = np.array(
        [feat[r["id"]][k] for k in ["background", "spectrum"] for r in train]
    )
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=500)).fit(
        samples, np.repeat([0, 1], len(train))
    )


def candidates(env):
    peaks, _ = find_peaks(
        env, height=np.percentile(env, 12) + 8, prominence=6, distance=27
    )
    for k in peaks:
        prev = np.flatnonzero(env[max(0, k - 24) : k] < env[k] - 8)
        begin = max(0, k - 24) + (prev[-1] + 1 if len(prev) else 0)
        yield int(begin), int(min(len(env), begin + 25))


def extract(labels, clear, controls, train, feat):
    gate = train_gate(train, feat)
    sources = {r["id"]: r for r in F.solo()}
    data = []
    for r in labels + controls:
        solo = "id" in r
        name = str(r["id"]) if solo else r["name"]
        row = sources[r["id"]] if solo else ROWS[r["rid"]]
        y = F.load(row)
        env, old = F.detect(F.power(y))
        item = {
            "name": name,
            "date": row["date"],
            "solo": solo,
            "clear": name in clear,
            "female": row["sex"] == "female" if solo else r["female"],
        }
        soft = [v for v in candidates(env) if v[1] - v[0] >= 9]
        detect = []
        if soft:
            keep = gate.predict(both(y, [[q] for q in soft]))
            detect = [q for q, k in zip(soft, keep) if k]
        for key, spans in [("old", old), ("local", soft), ("gate", detect)]:
            item[key + "starts"] = [a for a, b in spans]
            if len(spans) >= 2:
                for suffix, n in [("", 1), ("_third", max(1, len(spans) // 3))]:
                    item[key + suffix] = both(y, [spans[:n], spans[-n:]])
        data.append(item)
    return data


def hits(data, labels, key):
    g = {r["name"]: r for r in labels if "b" in r}
    vals = []
    for item in data:
        if item["name"] not in g:
            continue
        r = g[item["name"]]
        starts = item[key + "starts"]
        a, b = r["a"][0], r["b"]
        x = [s for s in starts if abs(s - a) <= 15]
        y = [s for s in starts if abs(s - b) <= 15]
        vals.append([bool(x), bool(y), any(i < j for i in x for j in y)])
    return dict(
        zip(["opening", "reply", "both"], np.sum(vals, axis=0).tolist()), n=len(vals)
    )


def main():
    labels, clear, train, _general, controls, feat = dataset()
    data = extract(labels, clear, controls, train, feat)
    out = {}
    for k in ("old", "local", "gate"):
        out[k + "_hits"] = hits(data, labels, k)
        print(k, out[k + "_hits"])
        for key in (k, k + "_third"):
            p = score(train, data, key, feat)
            g = [r for r in data if not r["solo"]]
            m = metric(g, p)
            solo = metric([r for r in data if r["solo"]], p)
            out[key] = {
                "all": m,
                "clear": metric([r for r in g if r["clear"]], p),
                "solo": {q: solo[q] for q in ["n", "switch"]},
            }
            print(key, m["ranked"], m["n"], m["both"], out[key]["solo"])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
