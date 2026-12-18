"""Check sensitivity to the conventional class and spectral table."""

import json
from dataclasses import replace

import quality as q

HASH = {
    "codamd.csv": "e3fc6b402eeafa94a168ed215255255ed3d3acbeef2d65abe54312526b42a899",
    "codasp.csv": "770af6f8057d6b88ccbf18b815015955795cbd7b20ae65733153d28cf117cb5b",
}


def table(name):
    path = q.c.ROOT / name
    if q.hashlib.sha256(path.read_bytes()).hexdigest() != HASH[name]:
        raise ValueError(name)
    with path.open(newline="") as stream:
        rows = list(q.csv.DictReader(stream))
    idx = {r["codanum"]: r for r in rows}
    assert len(idx) == len(rows)
    return idx


def alternate():
    timeline = q.c.read("later.csv")
    pairs, _ = q.lookup(timeline)
    md = table("codamd.csv")
    sp = table("codasp.csv")
    lookup = {
        (r["Tag"], int(r["Bout"]), float(r["TsTo"])): r["codaNUM2018"]
        for r in timeline
        if r["Whale"] == "1"
    }
    agree = 0
    for k, (code, kind) in pairs.items():
        key = lookup[k]
        assert sp[key]["handv"] == md[key]["handv"] == ("a" if code else "i")
        agree += 1
    result = {
        "matched": agree,
        "class_agreement": sum(
            int(md[lookup[k]]["codatype"] == kind) for k, (code, kind) in pairs.items()
        ),
    }
    events, _ = q.samples()
    groups = sorted({(r["Tag"], int(r["Bout"])) for r in timeline})
    alternate = []
    auto = []
    for obs in events:
        tag, num = groups[obs.bout]
        key = lookup[tag, num, obs.time]
        kind = md[key]["codatype"]
        if "NOISE" in kind:
            continue
        updated = replace(obs, kind=kind)
        alternate.append(updated)
        value = sp[key]["autovbycoda"]
        if value in ("a", "i"):
            auto.append(replace(updated, category=int(value == "a")))
    result["same_labels"] = q.summary(alternate)
    result["auto"] = q.summary(auto)
    return result


if __name__ == "__main__":
    results = alternate()
    (q.HERE / "alternate.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    print(results["matched"], results["class_agreement"])
    for key in ("same_labels", "auto"):
        d = results[key]
        print(key, d["n"], d["strata"], d["rates"], d["effect"]["p"], d["rotation_p"])
