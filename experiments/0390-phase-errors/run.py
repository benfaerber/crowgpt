"""Test synchronized acceleration and slowing against rhythm controls."""

from joint import HERE, S, c, reference, stats  # isort: skip
import json

from crowgpt.progress import Run


def run():
    bouts, largest, audit = c.load()
    ordinary = [b for b in bouts if b.day]
    extra = [b for b in bouts if not b.day]
    progress = Run("0390 Shared period changes", ["score", "cycles"])
    result = {"audit": audit}
    with progress.stage("score") as stage:
        for k, v in (
            ("main", ordinary),
            ("duet", [b for b in ordinary if len(b.voices) == 2]),
            ("smaller", [b for b in ordinary if b.unit != largest]),
            ("additional", extra),
        ):
            result[k] = stats(v)
        for k, kwargs in (
            ("narrow", {"limit": S // 2}),
            ("wide", {"limit": 3 * S // 2}),
            ("guard", {"guard": S // 20}),
            ("strict", {"lo": 3, "hi": 5}),
        ):
            result[k] = stats(ordinary, **kwargs)
        stage.update(1, 1)
    m = result["main"]
    with progress.stage("cycles") as stage:
        result.update(reference(ordinary, m, stage.update))
    g = m["gain"]
    result["passes"] = (
        g["mean"] > 0.05
        and g["ci"][0] > 0
        and g["p"] <= 0.05
        and result["rotate"]["p"] <= 0.05
        and m["agreement"] > 0.5
        and all(result[k]["gain"]["mean"] > 0 for k in ("duet", "smaller"))
    )
    a = result["additional"]
    result["repeats"] = result["passes"] and a["bouts"] >= 3 and a["gain"]["mean"] > 0
    return result


if __name__ == "__main__":
    result = run()
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for key, r in result.items():
        if isinstance(r, dict) and "gain" in r:
            print(
                key,
                r["n"],
                r["bouts"],
                round(r["paired"], 4),
                round(r["crossed"], 4),
                r["gain"]["ci"],
                r["gain"]["p"],
                round(r["agreement"], 4),
                round(r["still_close"], 3),
            )
    print(result["rotate"], result["reverse"])
