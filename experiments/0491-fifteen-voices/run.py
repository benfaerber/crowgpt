import json

import numpy as np
import partition as pt

pr = pt.pr
METHODS = ["full_plain", "first_plain", "length", "level"]
COLUMNS = ["ARI", "pair", "group", "exact", "possible", "tied", "mean_gap"]


def measure(g, m, sets, truth, mode):
    out = {}
    for k, ix in zip((5, 3), np.split(sets, 2), strict=True):
        space = pt.graph(k)
        for method in METHODS if mode == "independent" else METHODS[:1]:
            s = pt.normalize(m[method][ix[:, :, None], ix[:, None, :]])
            z, vals = pt.best(s, space)
            v = pt.compare(z, truth[ix], s, vals, k)
            top = np.argsort(-v[:, -1], kind="stable")[: len(v) // 10]
            label = f"{pt.N // k}_{method}"
            out[label] = v.mean(0).tolist()
            if method == "full_plain":
                out[label + "_top"] = v[top].mean(0).tolist()
                _, r = pr.nc.local(m[method][ix[:, :, None], ix[:, None, :]], truth[ix], k - 1)
                out[label + "_nearest"] = r.mean(1).tolist()
    return {"index": g.index, "calls": g.n_calls, "birds": g.n_birds, "scores": out}


def evaluate(s, p, st):
    modes = ["independent", "scramble"]
    if s != "contact":
        modes.append("recording")
    out = {}
    d = pt.vs.load(s)
    total = sum(sum(1 for _ in pr.nc.group_rows(d, m)) for m in modes)
    done = 0
    for mode in modes:
        groups = []
        for record in pr.data(s, mode, p):
            groups.append(measure(*record, mode))
            done += 1
            st.update(done, total)
        out[mode] = {"groups": groups, "scores": pr.means([g["scores"] for g in groups])}
    return out


def main():
    job = pt.Run("0491 Sort fifteen calls", [*pt.vs.SITES, "report"])
    p = pt.vs.rd.load()
    rows = {}
    for site in pt.vs.SITES:
        with job.stage(site) as st:
            rows[site] = evaluate(site, p, st)
    with job.stage("report"):
        result = {
            "metrics": COLUMNS,
            "nearest_metrics": ["group", "exact", "pair"],
            "draws": pr.N,
            "sites": rows,
        }
        for name, members in pr.TRANSFER.items():
            result[name] = {
                m: pr.means([rows[s][m]["scores"] for s in members]) for m in rows[members[0]]
            }
            v = result[name]["independent"]

            def passes(k, v=v):
                z = v[k + "_full_plain"]
                return (
                    z[0] >= 0.30
                    and z[3] >= 0.01
                    and all(z[h] > max(v[k + "_" + q][h] for q in ("length", "level")) for h in (0, 3))
                )

            result[name]["passes"] = {k: passes(k) for k in ("3", "5")}
            print(name, result[name]["passes"], v["3_full_plain"], v["5_full_plain"])
        (pt.HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
