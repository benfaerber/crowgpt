"""Use the 0223 cross-codec waveform search on the 84 new peak marks."""

import json
from concurrent.futures import ProcessPoolExecutor

from cards import OUT, F, catalog
from review import joined, save

# isort: split
import matches
from matches import graded


def refs():
    return [
        r | {"train": {"first": round(500 * r["a"]), "last": round(500 * r["b"])}}
        for r in joined()
        if r["kind"] == "peak" and r["mark"] == "R"
    ]


def screen():
    g = refs()
    src = {r["id"]: r for r in catalog()}
    matches.IDS = [r["id"] for r in g]
    assert len(set(matches.IDS)) == len(g)
    matches.M, matches.WAVES = matches.refs(src, g)
    new = {r["id"] for r in joined() if r["kind"] == "peak"}
    earlier = {r["id"] for r in graded()}
    jobs = [r for n, r in src.items() if r["prior"] or n in new or n in earlier]
    parts = OUT / "checks"
    parts.mkdir(exist_ok=True)
    found = []
    with (
        F.Run("0248 waveform duplicates", ["align"]).stage("align") as stage,
        ProcessPoolExecutor(4) as pool,
    ):
        for a in range(0, len(jobs), 100):
            h = jobs[a : a + 100]
            ids = [r["id"] for r in h]
            path = parts / f"{a}.json"
            rows = json.loads(path.read_text()) if path.exists() else {}
            if rows.get("ids") != ids or rows.get("ref") != matches.IDS:
                pairs = [p for z in pool.map(matches.search, h, chunksize=2) for p in z]
                save(path, {"ids": ids, "ref": matches.IDS, "links": pairs})
            else:
                pairs = rows["links"]
            found.extend(pairs)
            stage.update(a + len(h), len(jobs))
    save(OUT / "links.json", {"jobs": len(jobs), "pairs": found, "new": sorted(new)})


def check():
    z = json.loads((OUT / "links.json").read_text())
    h = z["pairs"]
    recovered = {v["a"] for v in h if v["a"] == v["b"] and v["wave"] > 0.99}
    assert recovered == {r["id"] for r in refs()}
    links = [v for v in h if v["a"] != v["b"] and v["linked"]]
    earlier = {v["a"] for v in links if v["b"] not in z["new"]}
    duplicates = {v["a"] for v in links if v["b"] in z["new"]}
    return {
        "references": len(recovered),
        "scanned": z["jobs"],
        "self": len(recovered),
        "earlier_matches": len(earlier),
        "other_fresh_matches": len(duplicates),
        "unique_without_links": len(recovered - earlier - duplicates),
    }, links


if __name__ == "__main__":
    screen()
    print(check()[0])
