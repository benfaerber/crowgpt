import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0501-a-calendar-without-the-voices"))
import untrained_voices as uv  # isort: skip

sic = uv.sic
ov = uv.ov
tw = uv.tw
ll = uv.ll
Run = ll.Run


def singles(a, f, sw, rules, stage):
    first = a["keep"] & a["first"]
    out = {}
    before = ov.masks(a)[0]
    for idx, key in enumerate(
        ("all", "voice", "short", "opening", "any", "prior_pair", "prior_opening", "prior_any")
    ):
        q = first & rules[key]
        group = {
            "full": ov.report(a, sw, q),
            "first_50": ov.report(a, sw, q & (a["index"] < 50)),
            "first_200": ov.report(a, sw, q & (a["index"] < 200)),
            "future": ov.report(a, sw, q, use_future=True),
            "before_food": ov.report(a, sw, q & before),
        }
        if key == "voice":
            group["shuffle"] = ov.permutation(a, sw, q)
        out[key] = group
        stage.update(idx + 1, 8)
    d = out["voice"]["full"]["difference"]
    passed = (
        d["mean"] >= 0.1
        and sum(x > 0 for x in d["by_listener"]) >= 10
        and out["voice"]["shuffle"]["difference"]["p"] <= 0.05
    )
    return out, passed


def comparisons(a, f, sw, rules, stage):
    first = a["keep"] & a["first"]
    out = {}
    for j, key in enumerate(("all", "voice", "short", "opening", "any")):
        q = first & rules[key]
        seen = q & (f["opening"] >= 0)
        one = uv.once(a["session"], f["opening"], seen)
        variants = {
            "filename": (q, a["stem"]),
            "opening": (seen, f["opening"]),
            "opening_first": (one, f["opening"]),
        }
        results = {}
        for k, (mask, ids) in variants.items():
            p = tw.compare(sw, tw.collect(a, sw, mask, ids))
            records = tw.details(p, a, sw)
            v = tw.stats(records)
            v["different_boxes"] = tw.stats([r for r in records if not r["same_box"]])
            if k == "opening" and key in ("voice", "short", "any"):
                v["reassigned"] = tw.shuffle(p, sw)
            results[k] = v
        out[key] = results
        stage.update(j + 1, 5)
    return out


def main():
    job = Run("0502 Old rule in a new voice", ["input", "switches", "pairs", "checks"])
    with job.stage("input"):
        a = ll.cached()
        sw = ov.calendar(a)
        f = sic.load()
        rules = uv.restrictions(a, f)
    with job.stage("switches") as st:
        switch, passed = singles(a, f, sw, rules, st)
    with job.stage("pairs") as st:
        pairs = comparisons(a, f, sw, rules, st)
    with job.stage("checks"):
        ref = json.loads((sic.PREV / "results.json").read_text())
        for k, v in ref["main"].items():
            assert v == pairs["all"]["filename"][k]
        assert switch["all"]["first_50"]["counts"]["old"][:2] == [292, 321]
        result = {"single": switch, "passes": passed, "matched": pairs}
        (HERE / "results.json").write_text(json.dumps(result, allow_nan=False, indent=1) + "\n")
        return result
