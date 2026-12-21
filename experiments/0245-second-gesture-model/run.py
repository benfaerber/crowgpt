"""Independent training. The human-labeled evaluation set stays fixed."""

import numpy as np
from twodecks import HERE, alignment, decks, models

# isort: split
from reverse import control, hooded, marked_test, records, segment_test
from reviewed import data
from voice_transfer import hand_models, predict, primary_input

# isort: split
from marked import save
from paired import bootstrap, contrasts, paired_stats, units


def video(train, test):
    g = [r for r in test if r["kind"] == "D"]
    scores = models(train) | hand_models()
    z = predict(g, scores, loo=False)
    result = {}
    for match in [False, True]:
        out = {}
        for name in scores:
            t = primary_input(z, name)
            a = units(contrasts(t, matched=match))
            rank = a[:, 3, 1]
            db = a[:, 3, -1]
            out[name] = {
                "rank": rank.mean(),
                "ci": bootstrap(rank),
                "higher": sum(a[:, 2, 1] > 0),
                "groups": len(a),
                "against_level": paired_stats(rank - db, False),
            }
        out["level"] = db.mean()
        result["matched" if match else "full"] = out
    return result


def main():
    first, second = decks()
    g, _ = data()
    m = models(second)
    out = records(g, m)
    out.update(
        control=control(g, second, m),
        segments=segment_test(g, m),
        marked=marked_test(m),
        hooded=hooded(m),
    )
    out["agreement"] = {k: alignment(first, second, k == "equal_display") for k in m}
    out["to_first"] = video(second, first)
    out["to_second"] = video(first, second)
    hand = hand_models()
    out["supervised_cosine"] = {}
    for name, model in hand.items():
        w = model[-1].coef_[0]
        w = w / np.linalg.norm(w)
        out["supervised_cosine"][name] = {
            k: [models(first)[k].w @ w, m[k].w @ w] for k in m
        }
    save(HERE / "results.json", out)
    print(out["primary"], out["control"], out["agreement"])
    print(out["marked"]["day"], out["segments"]["singles"])


if __name__ == "__main__":
    main()
