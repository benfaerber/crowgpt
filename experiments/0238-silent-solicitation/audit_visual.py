"""Audit time and clip coverage before opening the soundtracks."""

import json
from collections import Counter, defaultdict

from displays import HERE, OUT, VERSION, Corpus, duration, marks, read_screen, table

# isort: split
from labels import PriorLabels


def coverage(g, here=HERE, out_dir=OUT):
    times = json.loads((out_dir / "times.json").read_text())
    spans = defaultdict(list)
    assert len(g) == len(times)
    assert sorted(row[0] for row in times) == sorted(r["no"] for r in g)
    for i, a, _, n, read in times:
        assert n == read or any(r["kind"] == "X" and r["no"] == i for r in g)
        spans[i].append((a, a + read / 2))
    for r in table("extra.tsv", here):
        i = int(r["no"])
        a, b, fps = (float(r[k]) for k in ("start", "end", "fps"))
        spans[i].append((a, a + round((b - a) * fps) / fps))
    seconds = 0
    for r in g:
        seen = []
        i = r["no"]
        for a, b in sorted(spans[i]):
            if seen and seen[-1][1] >= a - 1e-6:
                x, y = seen.pop()
                a, b = x, max(b, y)
            seen.append((a, b))
        seconds += duration(seen)
        for a, b in r["active"] + r["inactive"] + [(t, t) for t in r["contacts"]]:
            # Rounded boundaries are only as accurate as the 2 Hz inspection.
            assert any(x - 0.25 <= a and b <= y + 0.25 for x, y in seen), (
                i,
                a,
                b,
                seen,
            )
    return seconds


def earlier():
    # The later bill and landmark measurements reuse the caller and silent sets.
    old = {v.key for v in PriorLabels(Corpus.load()).clips()}
    for num, file in [
        (130, "sheet_key"),
        (131, "sheet_key"),
        (134, "cards"),
        (135, "key"),
    ]:
        (path,) = OUT.parent.glob(f"{num:04d}-*/{file}.json")
        old.update(x["key"] for x in json.loads(path.read_text()))
    return old


def inventory(g, here=HERE, out_dir=OUT, version=VERSION):
    seconds = coverage(g, here, out_dir)
    prior = earlier()
    u = Counter(z["uploader"] for z in g if z["kind"] == "D" and z["paired"])
    rank = json.loads((out_dir / "ranking.json").read_text())
    screen = read_screen(here)
    width = 0.055 if "strips" in screen else 0.065
    result = {
        "marks_sha256": version,
        "indexed": len(Corpus.load().clips),
        "scanned": len(rank),
        "eligible": sum(z["size"] >= width and z["available"] >= 2 for z in rank),
        "screen": {
            k: len(v) if isinstance(v, list) else v
            for k, v in screen.items()
            if k != "signature"
        },
        "extra_sheets": len(table("extra.tsv", here)),
        "close_inspection_s": round(seconds, 2),
        "paired_upload_sizes": sorted(u.values(), reverse=True),
        "groups": {},
    }
    for kind in "DPCXH":
        group = [r for r in g if r["kind"] == kind]
        paired = [r for r in group if r["paired"]]
        result["groups"][kind] = {
            "clips": len(group),
            "uploaders": len({r["uploader"] for r in group}),
            "earlier_clips": sum(r["key"] in prior for r in group),
            "active_s": round(sum(duration(r["active"]) for r in group), 2),
            "inactive_s": round(sum(duration(r["inactive"]) for r in group), 2),
            "contacts": sum(len(r["contacts"]) for r in group),
            "paired": len(paired),
            "paired_with_contact": sum(bool(r["contacts"]) for r in paired),
            "paired_both_visible": sum(r["both"] == "1" for r in paired),
            "paired_uploaders": len({r["uploader"] for r in paired}),
            "paired_earlier_clips": sum(r["key"] in prior for r in paired),
        }
    return result


def main():
    s = json.dumps(inventory(marks()), indent=2)
    print(s)
    (HERE / "results.json").write_text(s + "\n")


if __name__ == "__main__":
    main()
