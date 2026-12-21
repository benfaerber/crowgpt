"""Read the fixed marks only against the deck that was actually viewed."""

import csv
import hashlib
import json
from pathlib import Path

from silent import OUT, Corpus, signature

HERE = Path(__file__).resolve().parent
VERSION = "8af00cc30f07522d2576dc267c4adba901dbdd72d5064ce2fc37d6f546c3018e"


def table(name, here=HERE):
    with (here / name).open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def read_screen(here=HERE):
    return json.loads((here / "screen.json").read_text())


def intervals(s):
    return [] if s == "-" else [tuple(map(float, p.split("-"))) for p in s.split(",")]


def duration(spans):
    return sum(b - a for a, b in spans)


def marks(here=HERE, out_dir=OUT, version=VERSION):
    assert hashlib.sha256((here / "marks.tsv").read_bytes()).hexdigest() == version
    screen = read_screen(here)
    g = json.loads((out_dir / "deck.json").read_text())
    assert signature(g) == screen["signature"]
    if "strips" in screen:
        assert screen["strips"] == len(g)
        assert not set(screen["inspect"]) & set(screen["possible_repeats_skipped"])
        assert sorted(set(screen["inspect"])) == screen["inspect"]
    else:
        assert sorted(
            i for k, v in screen.items() if k != "signature" for i in v
        ) == list(range(1, len(g) + 1))
    clips = Corpus.load().by_key
    out = []
    for row in table("marks.tsv", here):
        no = int(row["no"])
        z = g[no - 1]
        clip = clips[z["key"]]
        assert no == z["no"] and clip.uploader == z["uploader"]
        v = dict(row, no=no, clip=clip, uploader=clip.uploader, key=clip.key)
        for k in ["active", "inactive"]:
            v[k] = intervals(row[k])
        v["contacts"] = (
            []
            if row["contacts"] == "-"
            else list(map(float, row["contacts"].split(",")))
        )
        spans = sorted(v["active"] + v["inactive"])
        last = 0
        for a, b in spans:
            assert last <= a < b <= clip.duration_s + 0.03, (
                no,
                a,
                b,
                last,
                clip.duration_s,
            )
            last = b
        assert row["kind"] in list("DCPHX")
        assert bool(v["active"]) == (row["kind"] in "DPH")
        v["paired"] = min(duration(v[k]) for k in ["active", "inactive"]) >= 1.0 - 1e-7
        out.append(v)
    assert [v["no"] for v in out] == screen["inspect"]
    return out
