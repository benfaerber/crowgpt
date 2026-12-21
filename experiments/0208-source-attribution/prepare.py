"""Training and evaluation windows from 0206 independent runs."""

import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

from activity import (
    OUT,
    F,
    combine,
    compare,
    features,
    match,
    np,
    signature,
    sound,
    sources,
    templates,
)


def build(task):
    r, a, b, phase = task
    x = sound(r)
    pair = []
    for q in [a, b]:
        y = x[(q["start"] - 25) * 160 : (q["end"] + 25) * 160]
        t = [j - q["start"] for j in q["a"]]
        pair.append((y, t, q))
    refs = sources(r, [(q["start"], q["end"]) for q in [a, b]], a["side"])
    cal = {"own": templates(x, [a["spans"], b["spans"]])}
    if refs:
        cal["outside"] = templates(x, refs)

    def render(z, times, solo=None, p=None):
        y = np.zeros((2, len(z) // 160 + 1), "uint8")
        for j, q in enumerate([a, b]):
            for t, (u, v, *_) in zip(times[j], q["spans"]):
                y[j, t : t + v - u] = 1
        wv = signature(z)
        f = {key: features(z, g, wv) for key, g in cal.items()}
        q = compare(*times) if solo is None else None
        return {
            "truth": times,
            "solo": solo,
            "phase": p,
            "central": q["central"] if q else None,
            "x": f,
            "y": y,
        }

    clips = []
    for i in range(6):
        p = phase + i / 6
        z, t = combine(pair, p)
        clips.append(render(z, t, p=p))
    for i, (y, t, q) in enumerate(pair):
        z = np.pad(y, ((16000, 16000), (0, 0)))
        times = [[], []]
        times[i] = [j + 125 for j in t]
        clips.append(render(z, times, i))
    return {"id": r["id"], "who": r["who"], "species": r["species"], "clips": clips}


def main(half):
    OUT.mkdir(exist_ok=True, parents=True)
    jobs = match(half)
    with (
        F.Run(f"0208 activity windows {half}", ["features"]).stage("features") as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, r in enumerate(pool.map(build, jobs), 1):
            (OUT / f"{half}-{r['id']}.pkl").write_bytes(pickle.dumps(r, protocol=5))
            stage.update(i, len(jobs))


if __name__ == "__main__":
    main(int(sys.argv[1]))
