import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for slug in ["0481-subtracting-the-calendar", "0484-which-links-to-trust"]:
    sys.path.insert(0, str(HERE.parent / slug))
import dehistory as dh  # isort: skip
import link_margin as lm  # isort: skip
import json
from urllib.parse import urlsplit

import numpy as np

er = dh.er
ll = er.ll
fe = er.fe
OUT = ll.DATA / "experiments" / HERE.name
STYLE = HERE.parent / "0359-social-notebook" / "sheet.css"


def as_matrix(x):
    return [[float(b) if i != j else None for j, b in enumerate(row)] for i, row in enumerate(x)]


def values(payload):
    return json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")


def result(where):
    return json.loads((where / "results.json").read_text())


def scores(m, p):
    return fe.score(fe.center(m), p)


def study():
    a, last, dist = dh.le.inputs()
    c = dh.le.cases(a, last, dist)
    weight, _ = dh.crossfit(c)
    adjusted = dict(dh.variants(c, weight))["adjusted"]
    rows = []
    ids, jobs = er.designs(a)
    dates = er.actual(a)
    base = result(er.HERE)
    actual = result(lm.HERE)
    for i, margin in enumerate(actual["rows"]):
        ix = ids[i]
        times = dates[i]
        select = c.bird == i
        assert np.array_equal(c.goal[select], times)
        key = np.array([list(ix).index(k) for k in times])
        reorder = np.argsort(key)

        cells = np.ix_(np.flatnonzero(select)[reorder], ix)
        n = c.n[cells]
        w = c.w[cells]
        matrix = jobs["primary", i][0]
        z = adjusted[cells] / n
        off = ~np.eye(len(ix), dtype=bool)
        assert (n > 0).all() and np.array_equal((w / n)[off], matrix[off])
        ref = base["primary"]["by_listener"][i]
        assert ref["sequence"] == margin["sequence"]
        winner = key[np.array(ref["sequence"]) - 1]
        assert abs(scores(matrix, winner) - ref["best"]) < 1.0e-10
        assert abs(scores(matrix, key) - ref["true"]) < 1.0e-10
        for j, route in enumerate(margin["orders"]):
            alt = winner[route]
            assert abs(ref["best"] - scores(matrix, alt) - margin["dif"][j]) < 1.0e-10
        rows.append(
            {
                "rates": as_matrix(matrix),
                "adjusted": as_matrix(z),
                "n": as_matrix(n),
                "key": key.tolist(),
                "rank": ref["true_rank"],
                "orders": ref["examined"],
            }
        )
    previous = result(dh.HERE)
    checks = {
        mode: [base[mode]["hits"], base[mode]["right"]] for mode in ("primary", "symmetric", "previous")
    }
    checks["adjusted"] = [previous["adjusted"]["links"], previous["adjusted"]["pairs"]]
    assert checks == {
        "primary": [79, 523],
        "symmetric": [20, 319],
        "previous": [67, 406],
        "adjusted": [20, 377],
    }
    assert sum(len(r["key"]) - 1 for r in rows) == 119
    assert actual["summary"]["dif"]["top_two"] == 23 and actual["summary"]["dif"]["top_four"] == 39
    return {"rows": rows, "checks": checks}


def source_note(file):
    if not file.is_file():
        return []
    data = json.loads(file.read_text())
    for title, url in data:
        parsed = urlsplit(url)
        if not title or parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("Invalid source")
    return data


def build(data, credits):
    template = (HERE / "page.html").read_text()
    parts = {
        "sheet": STYLE.read_text() + "\n" + (HERE / "page.css").read_text(),
        "solver": (HERE / "order.js").read_text(),
        "view": (HERE / "view.js").read_text(),
        "payload": values({**data, "credits": credits}),
    }
    for key, content in parts.items():
        mark = "<!-- " + key + " -->"
        if template.count(mark) != 1:
            raise ValueError("Missing or duplicate marker " + key)
        template = template.replace(mark, content)
    return template


def main():
    data = study()
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "index.html"
    target.write_text(build(data, source_note(OUT / "credits.json")))
    print(target)
    return target
