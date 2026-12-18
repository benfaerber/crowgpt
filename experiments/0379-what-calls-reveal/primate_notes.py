"""Inspect the actual uninterrupted calls available to each interrupted parent."""

import sys
from bisect import bisect_left
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0428-delaying-the-next-turn"))
import delay_course as dc  # isort: skip

import finch_notes as fn
import numpy as np

se = dc.pe.se


def comparison_data(session_id, s):
    pool, starts = se.select(s)
    for x, controls in se.matches(pool):
        if not controls:
            continue

        def measure(c, x=x):
            a, b = se.placed(x, c)
            assert c.start < a < c.end
            actual = starts[bisect_left(starts, b) : bisect_left(starts, b + 10000)]
            # Store time from the end of the youngster, or the hypothetical
            # endpoint. Only adult onsets counted in the response are drawn.
            return [c.start - x.start, c.duration, *[k - b for k in actual]]

        nearby = sorted(
            controls, key=lambda a, x=x: (abs(a.start - x.start), abs(a.duration - x.duration), a.start)
        )
        yield {
            "file": session_id,
            "kid": 2 * s.family + s.children[0],
            "pulses": x.pulses,
            "on": x.onset - x.end,
            "off": x.finish - x.end,
            "real": measure(x),
            "choices": [measure(v) for v in nearby],
        }


def summary(data, guard=0, one=False):
    by = defaultdict(list)
    for c in data:
        keep = [r for r in c["choices"] if abs(r[0]) >= guard]
        if keep:
            part = keep[:1] if one else keep
            by[c["kid"]].append((len(c["real"]) > 2, np.mean([len(r) > 2 for r in part])))
    assert len(by) == 10
    return sum(map(len, by.values())), np.mean([np.mean(t, axis=0) for t in by.values()], axis=0)


@lru_cache(maxsize=1)
def tables():
    cohorts = fn.result("0428-delaying-the-next-turn")
    signals = []
    for k in ("paired", "parents", "siblings", "unrelated"):
        v = cohorts[k] if k == "unrelated" else cohorts[k]["main"]
        r = np.stack([v["observed"], v["control"]])
        assert r.shape == (2, 20) and np.all(np.diff(r) >= -1e-10)
        for col, name in [(9, "five"), (19, "ten")]:
            np.testing.assert_allclose(r[0, col] - r[1, col], v[name], atol=1e-12)
        signals.append(
            {
                "curves": r.tolist(),
                "animals": v["subjects"],
                "cases": v["included_cases"],
                "lower": v["lower"],
            }
        )
    rec, _, _ = dc.op.other()
    q = dc.stats(dc.collect(rec, {"main": {}})["main"], full=True)
    np.testing.assert_allclose([q["observed"], q["control"]], signals[0]["curves"], atol=1e-12)
    raw = fn.result("0424-after-an-interruption")["main"]
    shift = [
        {k: raw[m][k] for k in ("real", "shift", "real_n", "real_y", "mean_shift_n")}
        for m in ("five", "second", "ten")
    ]
    comp = fn.result("0426-when-the-control-hears-the-case")
    items = [r for i, s in enumerate(se.pw.family_records()) for r in comparison_data(i, s)]
    for guard, key in ((0, "main"), (20000, "far")):
        for one in [True, False]:
            n, y = summary(items, guard, one)
            val = comp[key]["all"]
            assert val["cases"] == n
            np.testing.assert_allclose(
                y, [val["focus"], val["nearest" if one else "all"]], rtol=0, atol=1e-12
            )
    return {"groups": signals, "shifts": shift, "cases": items}
