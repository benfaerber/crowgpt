"""Score complete events after learning activity on other recordists."""

import pickle

from activity import (
    HERE,
    OUT,
    F,
    match,
    np,
    onsets,
    probabilities,
    save,
    score,
    train_model,
)
from sklearn.model_selection import GroupKFold
from summary206 import evaluate


def samples(half):
    return [
        pickle.loads((OUT / f"{half}-{r['id']}.pkl").read_bytes())
        for r, *_ in match(half)
    ]


def fit(data):
    x = []
    y = []
    rng = np.random.default_rng(208)
    for row in data:
        for z in row["clips"]:
            for f in z["x"].values():
                select = slice(int(rng.integers(0, 4)), None, 4)
                x.append(f[:, select].reshape(-1, f.shape[-1]))
                y.append(z["y"][:, select].reshape(-1))
    return train_model(np.concatenate(x), np.concatenate(y))


def infer(model, data):
    for row in data:
        clips = []
        for z in row["clips"]:
            group = {k: z[k] for k in ["solo", "phase", "truth", "central"]}
            for label, x in z["x"].items():
                p = probabilities(model, x)
                group[label] = (x[:, :, 0], p)
            clips.append(group)
        yield {
            "id": row["id"],
            "who": row["who"],
            "species": row["species"],
            "clips": clips,
        }


def compute(half):
    data = samples(half)
    if half:
        model = pickle.loads((OUT / "train.pkl").read_bytes())
        return list(infer(model, data))
    parts = list(GroupKFold(n_splits=4).split(data, groups=[r["who"] for r in data]))
    out = []
    with F.Run("0208 learn activity", ["folds"]).stage("folds") as stage:
        for i, (t, u) in enumerate(parts):
            model = fit([data[j] for j in t])
            out.extend(infer(model, [data[j] for j in u]))
            stage.update(i + 1, len(parts) + 1)
        (OUT / "train.pkl").write_bytes(pickle.dumps(fit(data)))
        stage.update(5, 5)
    return out


def summary(data, label, tags):
    entries = []
    for r in data:
        if label not in r["clips"][0]:
            continue
        g = {
            "id": r["id"],
            "who": r["who"],
            "species": r["species"],
            "trials": [],
            "single": [],
        }
        for m in r["clips"]:
            t = {k: m[k] for k in ["phase", "central", "truth"]}
            energy, prob = m[label]
            for name, cut in tags:
                z = energy if cut < 0 else prob
                pred = [onsets(a > cut) for a in z]
                t[name] = score(pred, m["truth"])
                if m["solo"] is not None:
                    other = pred[1 - m["solo"]]
                    t[name]["ghost"] = len(other)
                    t[name]["train"] = any(
                        30 <= k - j <= 110 and 30 <= j - i <= 110
                        for i, j, k in zip(other, other[1:], other[2:])
                    )
            g["trials" if m["solo"] is None else "single"].append(t)
        entries.append(g)
    result = evaluate(entries, [name for name, c in tags])
    for name, cut in tags:
        z = result[name]
        solitary = [v[name] for r in entries for v in r["single"]]
        z["solo"] = {
            "clips": len(solitary),
            "three": sum(k["ghost"] >= 3 for k in solitary),
            "train": sum(k["train"] for k in solitary),
            "ghost": sum(k["ghost"] for k in solitary),
            "recall": sum(k["hit"] for k in solitary) / sum(k["n"] for k in solitary),
        }
        print(
            label,
            name,
            z["all"],
            round(z["recall"], 3),
            round(z["precision"], 3),
            z["exact"],
            z["paired"],
            round(z["found"], 3),
            z["solo"]["train"],
            z["solo"]["three"],
            z["phase_coverage"],
        )
    return result, entries


def run(half, reuse=False):
    file = OUT / f"scores{half}.pkl"
    if reuse:
        data = pickle.loads(file.read_bytes())
    else:
        data = compute(half)
        file.write_bytes(pickle.dumps(data))
    tags = [
        ("dB16", -16),
        ("dB12", -12),
        ("dB9", -9),
        ("low", 0.25),
        ("main", 0.5),
        ("high", 0.75),
    ]
    out = {}
    for key in ["own", "outside"]:
        out[key], g = summary(data, key, tags)
        save(OUT / f"{key}{half}.json", g)
    save(HERE / f"part{half}.json", out)
