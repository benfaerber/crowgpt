"""Cross-check observer assignments against the independent earlier key."""

import ast
import importlib.util
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "shared_mic", HERE.parent / "0182-shared-microphone/run.py"
)
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
from identity import F, pair, save
from timing import ROWS, marked
from validation import rule, series
from voice import patches


def dataset():
    first, extra, feat = series()
    tree = ast.parse((HERE.parent / "0140-who-answered/run.py").read_text())
    key = {
        i: k.targets[0].id == "NF"
        for k in tree.body
        if isinstance(k, ast.Assign) and k.targets[0].id in ("NF", "HF")
        for i in ast.literal_eval(k.value)
    }
    labels = [r | {"female": key[r["rid"]]} for r in marked() if r["group"] == "pair"]
    assert len(labels) == len(key) == 28
    clear = {r["key"]: r for r in shared.extract(True)}
    assert all(
        clear[r["name"]]["first"] == r["female"] for r in labels if r["name"] in clear
    )
    dates = {r["date"] for r in labels}
    train = [r for r in pair(first) if r["date"] not in dates]
    general = [
        r for r in first + extra if r["bird"] not in F.PAIR and r["date"] not in dates
    ]
    controls = [r for r in pair(first) if r["date"] in dates]
    return labels, clear, train, general, controls, feat


def both(y, spans):
    return [patches(y, q)["spectrum"] for q in spans]


def arrays(labels, clear, controls):
    data = []
    sources = {r["id"]: r for r in F.solo()}
    for r in labels + controls:
        solo = "id" in r
        name = str(r["id"]) if solo else r["name"]
        row = sources[r["id"]] if solo else ROWS[r["rid"]]
        y = F.load(row)
        env, spans = F.detect(F.power(y))
        item = {
            "name": name,
            "date": row["date"],
            "solo": solo,
            "clear": name in clear,
            "female": row["sex"] == "female" if solo else r["female"],
        }
        if len(spans) >= 2:
            n = max(1, len(spans) // 3)
            item["auto"] = both(y, [spans[:n], spans[-n:]])
        if not solo and "b" in r:
            a, b = r["a"][0], r["b"]
            item["marks"] = both(y, [[(u, min(len(env), u + 25))] for u in (a, b)])
            if min(a, b) >= 30:
                item["before"] = both(y, [[(u - 30, u - 5)] for u in (a, b)])
        if name in clear:
            item["two"] = [clear[name][s]["spectrum"] for s in ["opening", "reply"]]
        data.append(item)
    return data


def score(train, data, key, features):
    examples = []
    f = features.copy()
    g = [r for r in data if key in r]
    if not g:
        return {}
    for r in g:
        for i, x in enumerate(r[key]):
            u = (r["name"], i)
            f[u] = {"spectrum": x}
            examples.append({"id": u})
    p = rule(train, examples, f, "spectrum").reshape(-1, 2)
    return {r["name"]: q for r, q in zip(g, p)}


def metric(data, p):
    g = [r for r in data if r["name"] in p]
    if not g:
        return {}
    val = np.array([p[r["name"]] for r in g])
    y = np.array([r["female"] for r in g])
    correct = (val[:, 0] > val[:, 1]) == y
    both_correct = ((val[:, 0] > 0) == y) & ((val[:, 1] > 0) != y)
    days = sorted({r["date"] for r in g})
    rates = [np.mean([v for v, r in zip(correct, g) if r["date"] == d]) for d in days]
    return {
        "n": len(g),
        "dates": len(days),
        "ranked": int(correct.sum()),
        "both": int(both_correct.sum()),
        "switch": int(((val[:, 0] > 0) != (val[:, 1] > 0)).sum()),
        "female_first": [int(correct[y].sum()), int(y.sum())],
        "male_first": [int(correct[~y].sum()), int((~y).sum())],
        "date_mean": float(np.mean(rates)),
    }


def main():
    labels, clear, train, general, controls, feat = dataset()
    data = arrays(labels, clear, controls)
    out = {
        "train": len(train),
        "general": len(general),
        "dates": len({r["date"] for r in labels}),
    }
    for tag, tr in [("pair", train), ("other", general)]:
        for key in ["auto", "marks", "two", "before"]:
            p = score(tr, data, key, feat)
            for part, v in [
                ("all", [r for r in data if not r["solo"]]),
                ("clear", [r for r in data if r["clear"]]),
                ("rest", [r for r in data if not r["solo"] and not r["clear"]]),
                ("solo", [r for r in data if r["solo"]]),
            ]:
                q = metric(v, p)
                if not q:
                    continue
                if part == "solo":
                    q = {k: q[k] for k in ["n", "dates", "switch"]}
                out[tag + "_" + key + "_" + part] = q
                if tag == "pair" or part == "all":
                    print(
                        tag,
                        key,
                        part,
                        q["n"],
                        q.get("ranked"),
                        q.get("both"),
                        q["switch"],
                    )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
