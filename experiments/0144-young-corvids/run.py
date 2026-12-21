"""Check the frozen American Crow score in independently annotated juveniles."""

import hashlib
import json
import pickle
import re
import sqlite3
import sys
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0142-begging-or-foraging"))
from begging import DATA, KEYS, Run, extract, head, init

OUT = DATA / "experiments" / HERE.name
SPECIES = ["common-raven", "rook", "carrion-crow", "hooded-crow", "eurasian-jackdaw"]


def who(name):
    return hashlib.sha256(
        re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", name).casefold()).encode()
    ).hexdigest()


def rows():
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    archive = json.loads(next(HERE.parent.glob("0102*/labels.json")).read_text())
    exclude = {
        who(r["recordist"])
        for r in archive
        if r["witnessed"] and r["slug"] == "american-crow" and r["recordist"]
    }
    raw = [
        (i, sp, json.loads(z), path)
        for i, sp, z, path in db.execute(
            "SELECT id,slug,raw,file_path FROM recordings WHERE downloaded=1 order by id"
        )
        if sp in SPECIES and '"rmk"' in z
    ]
    db.close()
    exclude.add(
        Counter(
            who(r["rec"]) for i, sp, r, p in raw if sp == "hooded-crow"
        ).most_common(1)[0][0]
    )
    for i, sp, r, path in raw:
        if (
            not r["rec"]
            or who(r["rec"]) in exclude
            or not re.search(r"juvenile|nestling", r["stage"])
        ):
            continue
        try:
            day = date.fromisoformat(r["date"]).timetuple().tm_yday
        except ValueError:
            day = 0
        yield {
            "id": i,
            "path": path,
            "who": who(r["rec"]),
            "sp": sp,
            "tag": "beg" in r["type"].lower(),
            "juvenile": r["stage"] == "juvenile",
            "day": day,
        }


def data():
    OUT.mkdir(exist_ok=True, parents=True)
    dest = OUT / "scores.pkl"
    if dest.exists():
        return pickle.load(dest.open("rb"))
    todo = list(rows())
    result = []
    seen = set()
    with (
        Run("0144 juvenile transfer", ["extract"]).stage("extract") as stage,
        ProcessPoolExecutor(6, initializer=init) as pool,
    ):
        for i, r in enumerate(pool.map(extract, todo), 1):
            if r and r["sha"] not in seen:
                result.append(r)
                seen.add(r["sha"])
            if i % 20 == 0 or i == len(todo):
                stage.update(i, len(todo))
    m = head()
    for k in ["raw", "loud", "quiet"]:
        for r, v in zip(result, m.score("begging", np.stack([r[k] for r in result]))):
            r[k] = float(v)
    with dest.open("wb") as f:
        pickle.dump(result, f)
    return result


def assess(rows):
    rng = np.random.default_rng(144)
    people = sorted({r["who"] for r in rows})
    weights = np.vstack(
        [np.ones(len(people)), rng.exponential(size=(10000, len(people)))]
    )
    res = {}
    sims = defaultdict(list)
    for sp in SPECIES:
        g = defaultdict(list)
        for r in rows:
            if r["sp"] == sp:
                g[r["who"], r["tag"]].append(r)
        a, b = ([name for name, k in g if k == target] for target in (True, False))
        out = res[sp] = {"n": sum(map(len, g.values())), "pos": len(a), "neg": len(b)}
        if not a or not b:
            continue
        wa, wb = [weights[:, [people.index(n) for n in names]] for names in (a, b)]
        mask = np.not_equal.outer(a, b)
        total = ((wa @ mask) * wb).sum(1)
        for key in KEYS:
            x, y = (
                np.array([np.mean([r[key] for r in g[n, label]]) for n in names])
                for names, label in [(a, True), (b, False)]
            )
            win = mask * (0.5 + 0.5 * np.sign(x[:, None] - y))
            s = ((wa @ win) * wb).sum(1) / total
            if min(len(a), len(b)) >= 3:
                sims[key].append(s)
            out[key] = float(s[0])
    summary = {}
    for k, v in sims.items():
        s = np.mean(v, axis=0)
        lo, hi = np.percentile(s[1:], [2.5, 97.5])
        summary[k] = {"mean": s[0], "lo": lo, "hi": hi, "species": len(v)}
    return {
        "n": len(rows),
        "observers": len(people),
        "species": res,
        "summary": summary,
    }


def main():
    rows_scored = data()
    out = {
        "candidates": len(list(rows())),
        "all": assess(rows_scored),
        "juvenile": assess([r for r in rows_scored if r["juvenile"]]),
    }
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )
    print(out["all"]["summary"], out["juvenile"]["summary"].get("raw"))


if __name__ == "__main__":
    main()
