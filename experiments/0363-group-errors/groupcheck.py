"""Compare the error subset with additional names only after passing the original screen."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]

sys.path[:0] = [str(HERE.parent / k) for k in ("0357-audio-confidence", "0360-overlapping-birds")]

from collections import Counter, defaultdict

import numpy as np
from choruses import participants
from confidence import inputs
from match_calls import check
from precision import labeled
from rooks import SECOND

DRAWS = 19999


def eligible(g, marks, extended=False):
    out = {}
    for j, m in enumerate(marks):
        names = participants(g, m)
        if names and (extended or len(names) == 2 and m.end - m.start <= 2 * SECOND):
            out[j] = names
    return out


def align(a, b, marks):
    possible = [
        k
        for k, m in enumerate(marks)
        if m.name == "Pls" and 2 * (min(b, m.end) - max(a, m.start)) >= b - a
    ]
    return possible[0] if len(possible) == 1 else None


def permutations(g, lists, rng, draws):
    """One intact list per mark per shuffle. Reuse the draw whenever a mark recurs."""
    grouped = defaultdict(list)
    for j, names in lists.items():
        grouped[len(names)].append(j)
    assigned = {}
    for ids in grouped.values():
        labels = np.zeros((len(ids), g.size), bool)
        for i, j in enumerate(ids):
            labels[i, list(lists[j])] = True
        shuffled = rng.random((draws, len(ids))).argsort(1)
        indices = np.vstack([np.arange(len(ids)), shuffled])
        for i, j in enumerate(ids):
            assigned[j] = labels[indices[:, i]]
    return assigned


def analyze_file(g, marks, proposals, extended, rng, draws):
    stats = Counter()
    sums = np.zeros(draws + 1, int)
    assigned = None
    lists = eligible(g, marks, extended)
    seen = set()
    for guesses in proposals:
        stats["errors"] += 1
        refs = [align(a, b, marks) if y < 0 else -1 for a, b, y, n in guesses]
        if not all(z == -1 or z in lists for z in refs):
            continue
        if assigned is None:
            assigned = permutations(g, lists, rng, draws)
        assert guesses[0][-1] != guesses[1][-1] and any(z >= 0 for z in refs)
        seen.update(z for z in refs if z >= 0)
        success = np.ones(draws + 1, bool)
        for z, (_, _, truth, guess) in zip(refs, guesses):
            success &= assigned[z][:, guess] if z >= 0 else truth == guess
        key = "same" if refs[0] == refs[1] else "solo_group" if -1 in refs else "different"
        stats["eligible"] += 1
        stats[key] += 1
        stats[key + "_both"] += int(success[0])
        sums += success
    stats["distinct_groups"] += len(seen)
    stats["both"] += int(sums[0])
    return stats, sums


def report(stats, sums):
    actual = int(sums[0])
    assert actual == stats["both"]
    typical = float(sums[1:].mean())
    p = float((1 + (sums[1:] >= actual).sum()) / len(sums))
    return {
        **dict(stats),
        "shuffle": typical,
        "p": p,
        "lead": stats["eligible"] >= 10 and actual >= 2 * typical and p <= 0.05,
    }


def collect(folder, quality, files, groups):
    by_file = defaultdict(list)
    for year, part, raw, view in inputs(folder):
        g = groups[year]
        use = {s: files[year][s] for s in np.unique(part["stem"])}
        _, truth, _ = check(g, use, part)
        answers, _ = labeled(g, use, part, raw, view)
        keep = np.char.startswith(quality["date"], str(year))
        for k in ("pairs", "names", "stem"):
            np.testing.assert_array_equal(view[k], quality[k][keep])
        mask = (
            (quality["quality"][keep] >= 0.5)
            & (~answers["matched"])
            & np.isin(answers["issue"], ["chorus", "chorus / chorus"])
        )
        for k in np.flatnonzero(mask):
            guesses = [
                (part["start"][i], part["end"][i], truth[i], n)
                for i, n in zip(view["pairs"][k, :2], view["names"][k])
            ]
            by_file[view["stem"][k]].append(guesses)
    return by_file


def evaluate(folder, quality, files, groups):
    by_file = collect(folder, quality, files, groups)
    result = {}
    rng = np.random.default_rng(363)
    for rule in ("primary", "extended"):
        pooled = Counter()
        total = np.zeros(DRAWS + 1, int)
        rows = {}
        for year in (2020, 2022):
            row = Counter()
            sims = np.zeros_like(total)
            for stem, guesses in sorted(by_file.items()):
                if stem.startswith(str(year)):
                    item, s = analyze_file(
                        groups[year], files[year][stem], guesses, rule == "extended", rng, DRAWS
                    )
                    row += item
                    sims += s
            rows[str(year)] = report(row, sims)
            pooled += row
            total += sims
        rows["pooled"] = report(pooled, total)
        result[rule] = rows
        print(rule, rows["pooled"])
    return result
