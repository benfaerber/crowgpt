"""Score the fixed whole-recording pipeline, including false links."""

import json

from stream import SECOND  # isort: skip

import numpy as np
from identities import KEYS, detected, subset
from match_calls import check
from rooks import by_day, features, load, score
from voice import counts, network

DRAWS = 99999


def social(g, m):
    x = network(g, m)
    return {k: v for k, v in x.items() if k not in ("calls", "links", "rank", "first_fractional")} | {
        "links": x["links"],
        "rank": x["rank"][0],
    }


def probability(sims, obs):
    return (1 + int(np.sum(sims >= obs - 1e-12))) / (len(sims) + 1)


def rate(num, den):
    return float(num / den) if den else None


def switches(g, part, true, times, pairs, names, mask):
    i, j, _ = pairs
    valid = true >= 0
    same_file = part["stem"][i] == part["stem"][j]
    assert np.all(same_file)
    detected = (names[i] != names[j]) & mask
    matched = valid[i] & valid[j] & (np.abs(times[j] - times[i]) <= SECOND)
    genuine = matched & (true[i] != true[j])
    correct = true == names
    exact = genuine & correct[i] & correct[j]
    mate = np.zeros((g.size, g.size), bool)
    for k, idx in g.partners.items():
        mate[k, list(idx)] = True
    real_mate = genuine & mate[true[i], true[j]]
    guessed = detected & mate[names[i], names[j]]
    n = int(detected.sum())
    proper = int((detected & genuine).sum())
    named = int((detected & exact).sum())
    return {
        "id_hits": int(correct.sum()),
        "id_precision_matched": rate(correct.sum(), valid.sum()),
        "all_changes_given_detection": int(genuine.sum()),
        "accepted": n,
        "genuine": proper,
        "same_bird": int((detected & matched & ~genuine).sum()),
        "unmatched_or_outside": int((detected & ~matched).sum()),
        "both_names": named,
        "change_precision": rate(proper, n),
        "both_names_precision": rate(named, n),
        "real_mates_given_detection": int(real_mate.sum()),
        "detected_mate_switches": int((real_mate & detected).sum()),
        "predicted_mate_switches": int(guessed.sum()),
        "both_names_mate": int((real_mate & detected & exact).sum()),
    }, exact


def assessment(g, part, pred, files, rng):
    y = pred["voice"].argmax(1)
    pairs = pred["pairs"]
    for k in ("stem", "start", "end"):
        np.testing.assert_array_equal(pred[k], part[k])
    keep = np.ones(len(y), bool)
    truth = by_day(g, files).sum(0)
    true_mates = sum(truth[1, i, j] for i, mates in g.partners.items() for j in mates if i < j)
    checks, true, times = check(g, files, part)
    out = {
        "files": len(files),
        "dates": len({k[:8] for k in files}),
        "detection": checks,
        "reference": social(g, truth),
        "reference_mate_combinations": int(true_mates),
    }
    gate = pred["switch"] >= 0.5
    for key in [*KEYS, "unfiltered"]:
        labels = pred["voice" if key == "unfiltered" else key].argmax(1)
        take = gate if key != "unfiltered" else np.ones(len(gate), bool)
        diag, exact = switches(g, part, true, times, pairs, labels, take)
        m = counts(g, pairs[:, take], labels, keep)
        assert diag["accepted"] == m[1].sum() // 2
        out[key] = {**social(g, m), **diag}
        if key == "voice":
            graph = features(m)[0]
            sims = score(g, graph, g.relabel(rng, DRAWS))
            out["p"] = probability(sims, out[key]["rank"])
            out["delete_day"] = [
                float(score(g, features(counts(g, pairs[:, take], labels, part["date"] != d))[0]))
                for d in sorted({k[:8] for k in files})
            ]
            for name, use in [("exact", take & exact), ("remaining", take & ~exact)]:
                out[name] = social(g, counts(g, pairs[:, use], labels, keep))
    return out, sims


def analyze(folder, stems, filename):
    files, groups = load()
    all_dets = detected(folder)
    rng = np.random.default_rng(356)
    report = {}
    obs, top, unique, weight = 0.0, 0, 0, 0
    null = np.zeros(DRAWS)
    for year in [2020, 2022]:
        part = subset(all_dets, year)
        with np.load(folder / f"blind-{year}.npz", allow_pickle=False) as z:
            predictions = dict(z)
        refs = {s: files[year][s] for s in stems if int(s[:4]) == year}
        out, sims = assessment(groups[year], part, predictions, refs, rng)
        report[str(year)] = out
        n = len(groups[year].partners)
        obs += n * out["voice"]["rank"]
        top += out["voice"]["any_sex_first"]
        unique += out["voice"]["any_sex_unique"]
        null += n * sims
        weight += n
        print(year, {k: v for k, v in out["detection"].items() if k != "by_file"})
        print(out["voice"], out["p"], out["exact"], out["remaining"])
    p = probability(null, obs)
    above = all(r["voice"]["rank"] > 0.5 for r in report.values())
    report["pooled"] = {
        "rank": obs / weight,
        "p": p,
        "first": top,
        "unique": unique,
        "rank_lead": bool(p <= 0.05 and obs / weight >= 0.7 and above),
    }
    print(report["pooled"])
    filename.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    return report
