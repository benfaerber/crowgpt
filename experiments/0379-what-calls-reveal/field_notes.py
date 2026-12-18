"""Build the local, self-contained notebook from verified study outputs."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / v)
    for v in ("0359-social-notebook", "0371-seen-or-heard", "0377-magpie-response", "0378-which-threat")
]
from ledger import DATA, assemble, build  # isort: skip

import json
from urllib.parse import urlsplit

import crow_notes
import encounters
import finch_notes
import jays
import listener_notes
import mammals
import numpy as np
import primate_notes
import replies
import whales
from ledger import OUT as ROOK
from rook_examples import examples

OUT = DATA / "experiments" / HERE.name


def verify_links(credits):
    for pairs in credits.values():
        for title, url in pairs:
            q = urlsplit(url)
            if not (title and q.scheme == "https" and q.hostname):
                raise ValueError("Unexpected source note")


def values(v):
    return json.dumps(v, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")


def result(name, file="results"):
    return json.loads((HERE.parent / name / (file + ".json")).read_text())


def jay_series():
    root = "0371-seen-or-heard"
    train, test = jays.disjoint(jays.read())
    pred, b, _ = jays.fit(train, test, "raptor")
    x = test.x[..., 0].reshape(len(test.house), 4, 4)
    hits = [jays.decisions(pred, "raptor")]
    hits.extend(jays.decisions(x[:, :, k, None], "raptor") for k in range(4))
    order = ["wah_during", "wek_during", "wah_after", "wek_after"]
    check = result(root, "checks")["one_at_a_time"]
    targets = [result(root)["raptor"]["mean"], *(check[k]["mean"] for k in order)]
    u, codes = np.unique(test.house, return_inverse=True)
    scores = []
    for choices, expected in zip(hits, targets, strict=True):
        means = [float(choices[codes == i].mean()) for i in range(len(u))]
        assert np.isclose(np.mean(means), expected)
        scores.append({"outcomes": choices.tolist(), "mean": expected})
    return {"totals": x.tolist(), "sites": codes.tolist(), "modes": scores, "beta": b[:, 0].tolist()}


def chattering():
    d = replies.load()
    t = d["time"]
    report = result("0377-magpie-response")
    rows = []
    for key in "ABC":
        cluster = t[d["label"] == key]
        row = {"denominator": len(cluster), "times": sorted(cluster[np.isfinite(cluster)].tolist())}
        expected = report["treatment"][key]
        assert len(row["times"]) == expected["responders"] and len(cluster) == expected["trials"]
        for k, count in expected["replies"].items():
            assert int((cluster <= int(k)).sum()) == count
        assert int((cluster <= 8).sum()) == {"A": 10, "B": 3, "C": 3}[key]
        rows.append(row)
    return rows


def presentations():
    d = encounters.read()
    report = result("0378-which-threat")
    result_map = [
        ("hawk", "comparison", "count", report["hawk_vs_comparison"]),
        ("ground", "comparison", "count", report["checks"]["ground_vs_comparison"]),
        ("ground", "hawk", "duration", report["length"]),
        ("ground", "hawk", "count", report["checks"]["count_when_clear"]),
    ]
    modes = []
    for i, (a, b, key, expected) in enumerate(result_map):
        eligible = (d["clear"] > 0) if i >= 2 else d["clear"] >= 0
        row = encounters.summarize(d, a, b, eligible, d[key])
        assert np.isclose(row["score"], expected["score"])
        cells = []
        for (year, party), x, y in encounters.cells(d, a, b, eligible):

            def selected(ids, column):
                return sorted(d[column][ids].tolist())

            cells.append(
                {
                    "season": year,
                    "party": {
                        "single": "Singles",
                        "family(ies)": "Families",
                        "pair(s)": "Pairs",
                        "flock": "Flocks",
                    }[party],
                    "a": selected(x, key),
                    "b": selected(y, key),
                    "rate": row["cells"][year][party]["mean"],
                }
            )
        modes.append(
            {"score": row["score"], "n": row["trials"], "comparisons": row["contrasts"], "cells": cells}
        )
    return modes


def surround(base, extra):
    """Reuse the tested rook controls, sound examples and data checks in their entirety."""
    start = base.index("<header>")
    logo = base[start : base.index('  <div class="eyebrow issue">')]
    body = base[base.index("</header>") + 9 : base.index("</main>")]
    start_script = base[base.index("</main>") : base.index("</body>")]
    head = base[:start].replace("Who calls with whom?", "What calls reveal")
    head = head.replace("</style>", (HERE / "notebook.css").read_text() + "\n</style>")
    nav = (HERE / "chapters.html").read_text()
    assert nav.count("<!-- rooks -->") == 1
    assert body.count("<footer>") == 1
    nav = nav.replace("<!-- rooks -->", body.replace("<footer>", "<!-- exchange -->\n<footer>"))
    for part in ("crows", "exchange", "finches", "listeners", "marmosets"):
        marker = f"<!-- {part} -->"
        assert nav.count(marker) == 1
        nav = nav.replace(marker, (HERE / f"{part}.html").read_text())
    return (
        head
        + logo
        + nav
        + start_script
        + '<script type="application/json" id="evidence">'
        + values(extra)
        + "</script>\n<script>\n"
        + (HERE / "explore.js").read_text()
        + "\n"
        + (HERE / "whales.js").read_text()
        + "\n"
        + "\n".join(
            (HERE / f"{name}.js").read_text()
            for name in ("finches", "note_tools", "listeners", "marmosets", "corvids", "between")
        )
        + "\n</script>\n</body>\n</html>\n"
    )


def page():
    OUT.mkdir(parents=True, exist_ok=True)
    graph, (files, groups) = build()
    graph["examples"] = examples(files, groups)
    sources = OUT / "credits.json"
    credits = json.loads(sources.read_text()) if sources.exists() else {}
    verify_links(credits)
    graph["credits"] = (
        json.loads((ROOK / "credits.json").read_text()) if (ROOK / "credits.json").exists() else []
    )
    extra = {
        "crow": crow_notes.absent(),
        "ravens": crow_notes.rivals(),
        "exchange": crow_notes.exchange(files),
        "between": crow_notes.between(),
        "jay": jay_series(),
        "timing": chattering(),
        "predator": presentations(),
        "network": mammals.network(),
        "groups": mammals.result("0399-how-many-rooks")["all"],
        "triples": mammals.result("0373-third-voice", "additional")["pooled"]["identify"],
        "bats": mammals.tables(),
        "sound": mammals.bat_sounds(),
        "elephants": mammals.lengths(),
        "whales": whales.tables(),
        "finches": finch_notes.tables(),
        "listeners": listener_notes.tables(),
        "primate": primate_notes.tables(),
        "credits": credits,
    }
    return surround(assemble(graph), extra)
