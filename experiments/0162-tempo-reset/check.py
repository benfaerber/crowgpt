"""Separate a predictable restart from information specific to the preceding train."""

import json
from collections import defaultdict

from run import HERE, groups, load, np, samples, summary


def report(metrics):
    out = {}
    for key, cells in metrics.items():
        rows = [(w, len(v), np.mean(v, axis=0)) for (w, k), v in cells.items()]
        out[key] = summary(rows)
    return out


def check(files, typical):
    metrics = defaultdict(lambda: defaultdict(list))
    for f, x, y in samples(files):
        key = f["who"], f["rid"]
        a = np.diff(x["a"]) * 10
        b = np.diff(y["a"]) * 10
        p, q, z = a[0], a[-1], b[0]
        err = abs(p - z)
        metrics["typical"][key].append([abs(typical - z), err, abs(typical - z) - err])
        metrics["drop_rate"][key].append([float(q > z) + 0.5 * (q == z)])
        metrics["closer_rate"][key].append(
            [float(abs(q - z) > err) + 0.5 * (abs(q - z) == err)]
        )
        metrics["drift_abs"][key].append([err])
        metrics["both_slow"][key].append([float(q > p and b[-1] > z and q > z)])
        other = [
            np.diff(u["a"]) * 10
            for u in f["series"]
            if u["n"] >= 4 and u is not x and u is not y
        ]
        if other:
            alt = np.mean([abs(c[0] - z) for c in other])
            metrics["other_start"][key].append([alt, err, alt - err])
            metrics["other_reset"][key].append(
                [np.mean([abs(c[-1] - z) - abs(c[0] - z) for c in other])]
            )
        k = x["n"]
        controls = [v for v in f["series"] if v["n"] >= k + 2 and v is not y]
        if controls:
            diffs = [10 * np.diff(v["a"]) for v in controls]
            faux = np.mean([v[k - 2] - v[k] for v in diffs])
            skill = np.mean([abs(v[k - 2] - v[k]) - abs(v[0] - v[k]) for v in diffs])
            metrics["false_break"][key].append([q - z, faux, q - z - faux])
            metrics["false_gain"][key].append(
                [abs(q - z) - err, skill, abs(q - z) - err - skill]
            )
    for f in files:
        v = [np.diff(u["a"]) * 10 for u in f["series"] if u["n"] >= 4]
        if len(v) < 2:
            continue
        i, j = np.triu_indices(len(v), 1)
        s, e = [
            np.mean([abs(v[a][k] - v[b][k]) for a, b in zip(i, j)]) for k in (0, -1)
        ]
        metrics["dispersion"][f["who"], f["rid"]].append([s, e, e - s])
    return report(metrics)


if __name__ == "__main__":
    data = dict(groups(load()))
    typical = float(
        np.median([np.diff(x["a"])[0] * 10 for f, x, y in samples(data["train"])])
    )
    out = {"typical": typical}
    for group in ("train", "test", "common-raven"):
        out[group] = check(data[group], typical)
        for k, s in out[group].items():
            if group == "test" or k in ("other_start", "dispersion", "false_break"):
                print(
                    group,
                    k,
                    s["people"],
                    s["pairs"],
                    np.round(s["means"][:-1] + s["delta"], 3),
                )
    (HERE / "check.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
