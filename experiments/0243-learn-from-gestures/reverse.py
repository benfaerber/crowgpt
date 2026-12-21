"""Can visible gestures alone teach which sound is begging? Reusable on a second deck."""

import sys
from pathlib import Path

import numpy as np
from sklearn.preprocessing import normalize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0242-sound-beyond-level"))
from transfer_eval import hooded, marked_test, score, seasonal, segment_test, within
from voice_transfer import display_model, video_rows

# isort: split
from marked import by, save
from paired import holm, paired_stats
from reviewed import data
from scores import rank


def records(g, models):
    z = score(g, models)
    calls = [r for r in z if r["crow"]]
    groups = []
    for h in by(calls, "id").values():
        yes = [r for r in h if r["beg"]]
        no = [r for r in h if not r["beg"]]
        if yes and no:
            groups.append(
                {
                    "rec": h[0]["rec"],
                    "yes": len(yes),
                    "no": len(no),
                    **{
                        name: rank([r[name] for r in yes], [r[name] for r in no])
                        for name in [*models, "level"]
                    },
                }
            )
    estimates = {}
    for name in [*models, "level"]:
        v = np.array(
            [np.mean([r[name] for r in a]) for a in by(groups, "rec").values()]
        )
        estimates[name] = paired_stats(v - 0.5) | {"ranks": v, "rank": v.mean()}
    adj = holm([estimates[k]["p"] for k in models])
    for v, name in zip(adj, models, strict=True):
        estimates[name]["p_holm"] = v
    result = {
        "files": len(groups),
        "beg": sum(r["yes"] for r in groups),
        "other": sum(r["no"] for r in groups),
        "primary": estimates,
    }
    names = [*models, "level"]
    for k in ("alert", "mob", "rattle", "softSong"):
        subset = [r for r in calls if r["beg"] or r["flags"].get(k)]
        neg = [r for r in subset if not r["beg"]]
        if not neg:
            continue
        result[k] = {
            "neg": len(neg),
            "by_recordist": within(subset, names, ["rec"]),
            "pooled": {
                s: rank([r[s] for r in subset if r["beg"]], [r[s] for r in neg])
                for s in names
            },
        }
    return result


def control(g, videos, models):
    """Flip whole training uploaders, then test again on the fixed within-file pairs."""
    diffs = []
    for r in by([r for r in g if r["crow"]], "id").values():
        yes = [v["x"] for v in r if v["beg"]]
        no = [v["x"] for v in r if not v["beg"]]
        if yes and no:
            d = (
                normalize(np.stack(yes))[:, None, :]
                - normalize(np.stack(no))[None, :, :]
            )
            diffs.append(d.reshape(-1, d.shape[2]))
    # All informative files have separate recordists in this evaluation.
    assert len(diffs) == 15
    rng = np.random.default_rng(243)
    out = {}
    for name, model in models.items():
        from paired import contrasts

        train = contrasts(
            [r for r in videos if r["kind"] == "D"], matched=name == "equal_display"
        )
        slopes = []
        for group in by(train, "uploader").values():
            vec = []
            for r in group:
                x = normalize(r["x"])
                i, j = r["i"], r["j"]
                if name == "equal_display":
                    a, b = np.where(
                        np.abs(r["s"][i, -1, None] - r["s"][j, -1][None, :]) <= 1
                    )
                    i, j = i[a], j[b]
                vec.append(x[i].mean(0) - x[j].mean(0))
            slopes.append(np.mean(vec, 0))
        basis = np.stack(slopes)
        np.testing.assert_allclose(
            normalize(basis.mean(0)[None])[0], model.w, atol=1e-6
        )
        signs = rng.choice([-1, 1], size=(len(basis), 19999))
        signs = np.column_stack((np.ones(len(basis)), signs))
        r = np.mean(
            [np.mean(0.5 + 0.5 * np.sign((d @ basis.T) @ signs), 0) for d in diffs], 0
        )
        out[name] = {
            "real": r[0],
            "shuffle_ci": np.percentile(r[1:], [2.5, 97.5]),
            "q": np.mean(r >= r[0] - 1e-9),
        }
    return out


def main():
    z = video_rows()
    g, _ = data()
    models = {"display": display_model(z), "equal_display": display_model(z, True)}
    result = records(g, models)
    assert all(v["n"] == result["files"] for v in result["primary"].values())
    result["control"] = control(g, z, models)
    result["segments"] = segment_test(g, models)
    result["marked"] = marked_test(models)
    result["hooded"] = hooded(models)
    result["seasonal"] = seasonal(models)
    save(HERE / "results.json", result)
    print(result["primary"], result["control"])
    print(result["marked"], result["hooded"])


if __name__ == "__main__":
    main()
