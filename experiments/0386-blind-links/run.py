"""Check precise events independently of inferred relationships."""

from support import HERE, VARIANTS, YEARS, archive, assign, model_folder, np, read_single  # isort: skip

import json
from collections import defaultdict

import graphs as graph
import metrics as m
import moments as ev
from candidates import dest
from crowgpt.progress import Run
from rooks import load
from twotimes import args


def read_votes(path, y):
    return {k: archive(path / f"{k}-{y}.npz") for k in ("single", "change", "overlap")}


def top(tables):
    result = {}
    for k, s in tables.items():
        take = graph.highest(s)
        result[k] = {i: v[take] for i, v in s.items()}
    return result


def onsets(batch, y):
    solo = read_single(batch, y)
    duet = archive(batch.dest / f"blind-{y}.npz")
    i, j = solo["pairs"][:2].astype(int)
    return {"change": np.minimum(solo["start"][i], solo["start"][j]), "overlap": duet["start"]}


def claims(time, votes):
    guesses = defaultdict(list)
    for k, t in time.items():
        s = votes[k]
        for stem, start, a, b, score in zip(
            s["stem"], t[s["event"]], s["first"], s["second"], s["weight"], strict=True
        ):
            assert a != b
            guesses[str(stem)].append(ev.Item(int(start), tuple(sorted((int(a), int(b)))), float(score)))
    return guesses


def proposals(batch, g, files, y, length, days, sets, rng):
    dt = np.array([sum(length[s] for s in files if s[:8] == d) for d in days])
    ref = {s: ev.actual(g, marks)[1] for s, marks in files.items()}
    total = sum(map(len, ref.values()))
    n = len(days)
    drawn = rng.multinomial(n, np.ones(n) / n, m.NBOOT)
    budget = np.ceil(5 * (drawn @ dt) / m.HOUR).astype(int)
    times = onsets(batch, y)
    rows, hits = {}, {}
    for k, votes in sets.items():
        p = claims(times, votes)
        records = {s: ev.audit(ev.suppress(p[s]), ref[s], g) for s in files}
        z = m.combine(records, days)
        hits[k] = m.redraw(z, drawn, budget)
        s = m.summary(z, total, dt.sum())
        s.update(ci=m.ci(hits[k] / budget), change_ci=m.ci((hits[k] - hits["previous"]) / budget))
        rows[k] = {"pair": s}
    return rows, (budget, hits)


def networks(batch, g, files, y, days, sets):
    out = {"reference": graph.labels(g, files, days), "original": graph.baseline(batch, g, y, days)}
    accuracy = {}
    for key, votes in sets.items():
        good = assign(batch, y, votes, files, g.names)
        mode = "top" if key == "previous_top" else "combined"
        out[key] = graph.make(g, days, votes, good, mode)
        if key == "direct":
            for branch in ("correct", "errors", "separate", "groups"):
                out[branch] = graph.make(g, days, votes, good, branch)
            accuracy = {k: graph.precision(votes[k], good[k]) for k in votes}
    np.testing.assert_allclose(out["direct"][:, 1], out["correct"][:, 1] + out["errors"][:, 1])
    return out, accuracy


def assess(g, mats, rng):
    n = len(mats["direct"])
    ref = graph.normalize(mats["reference"].sum(0))
    scores = {k: graph.summary(g, values, ref) for k, values in mats.items()}
    pred = graph.normalize(mats["direct"].sum(0))
    null = graph.first(g, pred, g.relabel(rng, 99999))
    counts = rng.multinomial(n, np.ones(n) / n, size=20000)
    draws = {
        k: graph.first(g, graph.redraw(mats[k], counts)) for k in ("direct", "previous", "previous_top")
    }
    omit = graph.first(g, graph.redraw(mats["direct"], np.ones((n, n)) - np.eye(n)))
    return scores, null, draws, omit


def interval(x):
    return np.quantile(x, [0.025, 0.975], method="inverted_cdf").tolist()


def uncertainty(scores, null, draws):
    direct = draws["direct"]
    return {
        "p": float((1 + np.count_nonzero(null >= scores["direct"]["first"])) / (1 + len(null))),
        "null_mean": float(null.mean()),
        "ci": interval(direct),
        "change": interval(direct - draws["previous"]),
        "change_vs_top": interval(direct - draws["previous_top"]),
    }


def pooled_network(scores, groups):
    out = {}
    for key in scores[0]:
        values = [s[key] for s in scores]
        n = [len(groups[y].partners) for y in YEARS]
        out[key] = {
            "first": sum(v["first"] for v in values),
            "rank": float(np.average([v["rank"] for v in values], weights=n)),
            "ordering": float(
                np.average(
                    [v["ordering"] for v in values],
                    weights=[v["birds_with_comparisons"] for v in values],
                )
            ),
        }
    return out


def run(batch):
    files, groups = load()
    length = batch.lengths()
    rng = np.random.default_rng(386)
    study = Run("0386 Named events and links " + batch.dest.name, ["A", "B"])
    graph_draws, results, event_draws, events = [], {}, [], {}
    for key, y in zip(("A", "B"), YEARS, strict=True):
        with study.stage(key) as stage:
            selected = {s: files[y][s] for s in batch.stems if s.startswith(str(y))}
            days = sorted({s[:8] for s in selected})
            raw = read_votes(dest(batch), y)
            variants = {v: read_votes(model_folder(batch, v), y) for v in VARIANTS}
            sets = {
                "previous": raw,
                "direct": top(variants["direct"]),
                "all": variants["direct"],
                "plus": top(variants["plus"]),
            }
            events[key], draw = proposals(batch, groups[y], selected, y, length, days, sets, rng)
            event_draws.append(draw)
            stage.update(1, 2)
            arrays, truth = networks(batch, groups[y], selected, y, days, sets | {"previous_top": raw})
            scores, null, hits, omit = assess(groups[y], arrays, rng)
            graph_draws.append((scores, null, hits))
            results[key] = {
                "events": events[key],
                "graph": scores,
                "assignments": truth,
                "omit_date": omit.tolist(),
                "check": uncertainty(scores, null, hits),
            }
            stage.update(2, 2)
    combined = pooled_network([s for s, n, h in graph_draws], groups)
    null = sum(n for s, n, h in graph_draws)
    hits = {k: sum(h[k] for s, n, h in graph_draws) for k in graph_draws[0][2]}
    check = uncertainty(combined, null, hits)
    pooled = m.pool(events, event_draws, primary="direct", target=0.6)
    first = combined["direct"]["first"]
    check["passes"] = (
        first >= 10
        and check["p"] <= 0.05
        and combined["errors"]["first"] < combined["correct"]["first"]
        and all(
            values["graph"]["direct"]["first"] > values["graph"]["original"]["first"]
            for values in results.values()
        )
    )
    results["pooled"] = {"events": pooled, "graph": combined, "check": check}
    return results


if __name__ == "__main__":
    batch = args()
    result = run(batch)
    target = HERE / ("results.json" if batch.dev else "additional.json")
    target.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result["pooled"])
