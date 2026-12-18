"""Separate element measurements from experimental treatments."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0396-live-and-replayed")]
import call_tables as ct  # isort: skip

import hashlib
import os
from collections import Counter, defaultdict

DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()

SOURCE = DATA / "research" / "outside-fairy-alarm"
NATURAL = "Natural_Acoustic_Measurements"
SYNTHESES = "Synthetic_and_Natural_Acoustic_Measurements"
PLAYBACK = "Playback_Results"
DIGEST = {
    NATURAL: "adab6247df7dab2d781c20c6bf5ee2c777c76c4709b934e51c1b7547968bb7e1",
    SYNTHESES: "df19e4c5096dd74b0ea47db4459fbe1f853551e8ac02ef792f98e1ac26864d87",
    PLAYBACK: "f2ac58bef265aeb211e99bd32f04e11458a969f2d3fbc07b74a83833610e650a",
}
AERIAL = "Aerial"
MOB = "Mobbing"
CHANGED = "flat no hook at aerial PF"
NAT = ("Natural Aerial", "Natural Mobbing")
HYBRID = ("Flat", "No Hook", "Hook.Aerial", "flat no hook", "no hook at aerial PF", CHANGED)
SYNTH = (AERIAL, MOB, *HYBRID)
FLAGS = ("base", "no_hook", "flat", "high_peak")
CELLS = {
    AERIAL: "1111",
    MOB: "0000",
    "Flat": "0010",
    "No Hook": "0100",
    "Hook.Aerial": "1011",
    "flat no hook": "0110",
    "no hook at aerial PF": "0101",
    CHANGED: "0111",
}


def table(key):
    path = SOURCE / (key + ".xlsx")
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST[key]:
        raise ValueError("Check worksheet version")
    (rows,) = ct.sheets(path).values()
    return rows[1:]


def acoustics():
    a = table(NATURAL)
    s = table(SYNTHESES)

    def key(q):
        return q["B"], q["C"].split()[-1], q["A"]

    def width(q):
        return float(q["G"]) - float(q["F"]) - float(q["H"])

    full = [q for q in a if q["D"] == "full"]
    core = [q for q in a if q["D"] == "excluding hook" or q["C"] == "aerial"]
    n = [q for q in s if q["C"].startswith("natural")]
    z = [q for q in s if q["C"].startswith("synthetic")]
    assert len(a) == 128 and len(s) == 64 and len(n) == len(z) == 32
    assert len(full) == len(core) == len(set(map(key, full))) == 80
    assert set(map(key, full)) == set(map(key, core))
    assert set(map(key, z)) == set(map(key, n)) <= set(map(key, full))
    assert len(set(map(key, z))) == 32 and all(q["D"] == q["L"] for q in s)
    assert all(abs(width(q)) < 1e-6 for q in s + core)
    bad = [i for i, q in enumerate(full) if abs(width(q)) > 1e-6]
    assert len(bad) == 1
    fixed = [{**q, "H": str(float(q["G"]) - float(q["F"]))} for q in full]
    return {"core": core, "full": full, "remeasured": n, "synthetic": z, "fixed_width": fixed}, {
        "territories": len({q["B"] for q in a}),
        "natural_elements": len(full),
        "hook_removed": len(a) - len(full),
        "width_discrepancies": len(bad),
        "width_error": width(full[bad[0]]),
        "matched_endpoint_keys": len(set(map(key, z))),
        "endpoint_duration_duplicate": len(s),
    }


def design():
    r = table(PLAYBACK)
    assert len(r) == 240 and len({q["C"] for q in r}) == 41
    assert len({q["B"] for q in r}) == 23
    territories = {q["B"].lower() for q in r}
    assert len(territories) == 22
    subjects = {}
    exp = defaultdict(list)
    for q in r:
        q["area"] = q["B"].lower()
        q["y"] = int(q["E"] == "fearful")
        assert q["E"] in ("fearful", "other") and q["F"] in ("scan", "fearful", "none")
        assert q["y"] == int(q["F"] == "fearful")
        assert subjects.setdefault(q["C"], (q["area"], q["H"])) == (q["area"], q["H"])
        exp[q["A"], q["area"]].append(q)
        if q["D"] == "Control":
            assert all(q[k] == "n/a" for k in "IJKL")
            continue
        t = q["D"].replace("Natural ", "")
        z = [int(q["I"] == "Aerial"), int(q["L"] == "No"), int(q["J"] == "Flat"), int(q["K"] == "Yes")]
        assert "".join(map(str, z)) == CELLS[t]
        q["x"] = z
    assert len(exp) == 64
    audit = {
        "raw_territories": 23,
        "merged": 22,
        "listeners": len(subjects),
        "substitutions": {},
        "order_repeats": {},
        "arms": {},
    }
    for k, size in zip("1234", [5, 4, 2, 4], strict=True):
        blocks = [v for (a, _), v in exp.items() if a == k]
        assert len(blocks) == 16
        groups = Counter(q["D"] for block in blocks for q in block)
        assert list(groups.values()) == [16] * size
        assert Counter(b[0]["H"] for b in blocks) == {"male": 8, "female": 8}
        for b in blocks:
            assert len({q["H"] for q in b}) == 1 and len(b) == len({q["D"] for q in b}) == size
            order = sorted(int(q["G"]) for q in b if q["D"] != "Control")
            assert order == list(range(1, len(order) + 1))
        audit["substitutions"][k] = sum(len({q["C"] for q in b}) > 1 for b in blocks)
        audit["order_repeats"][k] = sum(len({q["G"] for q in b}) < size for b in blocks)
        audit["arms"][k] = sorted(groups)
    return r, audit
