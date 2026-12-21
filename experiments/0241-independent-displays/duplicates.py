"""Content screen without sound. Includes all previously viewed strips."""

import json

import numpy as np
from visual import HERE, OUT, ClipIndex, Run, candidates, deck, signature


def sampled(r):
    x = ClipIndex.of(r["key"]).scene_general
    idx = np.linspace(0, len(x) - 1, min(32, len(x))).round().astype(int)
    x = x[idx].astype("f")
    return x / np.maximum(1e-8, np.linalg.norm(x, axis=1, keepdims=True))


def main():
    first = deck()
    new = candidates()
    assert signature(new) == json.loads((HERE / "screen.json").read_text())["signature"]
    assert not ({r["uploader"] for r in first} & {r["uploader"] for r in new})
    rows = first + new
    g = []
    with Run("0241 duplicate check", ["scan"]).stage("scan") as stage:
        for i, r in enumerate(rows, 1):
            g.append(sampled(r))
            if i % 100 == 0:
                stage.update(i, len(rows) + len(new))
        starts = np.cumsum([0] + [len(x) for x in g])
        x = np.row_stack(g)
        pairs = []
        for i, q in enumerate(new, len(first)):
            sim = g[i] @ x[: starts[i]].T
            same = np.maximum.reduceat(sim, starts[:i], axis=1)
            for j in np.flatnonzero((same.max(0) > 0.93) | (same.mean(0) > 0.84)):
                pairs.append(
                    [
                        q["no"],
                        238 if j < len(first) else 241,
                        rows[j]["no"],
                        round(float(same[:, j].max()), 5),
                        round(float(same[:, j].mean()), 5),
                        q["uploader"] == rows[j]["uploader"],
                    ]
                )
            if (i + 1) % 25 == 0 or i + 1 == len(rows):
                stage.update(len(rows) + i + 1 - len(first), len(rows) + len(new))
    (OUT / "pairs.json").write_text(json.dumps(pairs))
    print(len(pairs))
    for k in (3, 4):
        for p in sorted(pairs, key=lambda p: -p[k])[:20]:
            print(*p)


if __name__ == "__main__":
    main()
