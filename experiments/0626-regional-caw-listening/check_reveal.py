"""Post-reveal checks. The decision itself stays in the original scorer."""

import json
from collections import defaultdict

from fieldserver.core.paths import database_path
from fieldserver.stores.listening import ListeningStore
from regional_sitting.draw import HERE, RATE, WORK, digest, save
from regional_sitting.references import CLIPS, NAME
from regional_sitting.registration import check_audio, verify_draws
from regional_sitting.schedule import filename, schedule
from regional_sitting.score import read_results


def counts(grades):
    return {"region": sum(g > 0 for g in grades), "tie": grades.count(0),
            "crowgpt2": sum(g < 0 for g in grades)}


def check(store):
    primary = read_results(store)
    if primary.get("status") == "pending":
        return primary
    pool = store.pool_by_name(NAME)
    for key, path in (("plan", HERE / "PLAN.md"), ("draw_ledger", WORK / "draws.json"),
                      ("reference_ledger", WORK / "references.json")):
        if digest(path) != pool["spec"][key]:
            raise ValueError("Plan or audio ledger changed")

    draws = json.loads((WORK / "draws.json").read_text())["rows"]
    real = json.loads((WORK / "references.json").read_text())["rows"]
    verify_draws(draws)
    sources = dict(draws, real=real)
    files = {filename(row): (arm, row) for arm, rows in sources.items() for row in rows}
    check_audio(CLIPS, [row for _, row in files.values()])
    answers = store.rows(pool["id"])
    by_region, by_order, by_length = defaultdict(list), defaultdict(list), defaultdict(list)
    original, latest = {}, {}
    for row, planned in zip(answers, schedule(draws, real), strict=True):
        if any(row[k] != v for k, v in planned.items()):
            raise ValueError("Saved trial differs from the original schedule")
        if row["kind"] == "catch":
            continue
        # Resolve each grade directly from the verified WAVs, independently of first_arm.
        first, a = files[row["first_clip"]]
        second, b = files[row["second_clip"]]
        if {first, second} != {"candidate", "crowgpt2"}:
            raise ValueError("Missing generated clip")
        order = "first" if first == "candidate" else "second"
        candidate, incumbent = (a, b) if order == "first" else (b, a)
        grade = row["grade"] if order == "first" else -row["grade"]
        latest[candidate["seed"]] = grade
        if row["kind"] == "repeat":
            continue
        original[candidate["seed"]] = grade
        by_region[candidate["region"]].append(grade)
        by_order[order].append(grade)
        gap = candidate["samples"] - incumbent["samples"]
        by_length["longer" if gap > 0 else "shorter" if gap < 0 else "equal"].append(grade)
        if abs(gap) <= RATE / 2:
            by_length["within_half_second"].append(grade)

    if counts(list(original.values())) != {"region": primary["regional_wins"],
                                           "tie": primary["ties"],
                                           "crowgpt2": primary["crowgpt2_wins"]}:
        raise ValueError("Model assignments disagree with the primary result")
    return {
        "verified_wavs": len(files),
        "both_options_played": sum(bool(r["plays_first"] and r["plays_second"]) for r in answers),
        "by_request": {k: counts(v) for k, v in sorted(by_region.items())},
        "regional_clip_position": {k: counts(v) for k, v in by_order.items()},
        "regional_clip_length": {k: counts(v) for k, v in by_length.items()},
        "using_last_answer_per_pair": counts(list(latest.values())),
    }


if __name__ == "__main__":
    result = check(ListeningStore(database_path().resolve(strict=True)))
    if result.get("status") != "pending":
        save(HERE / "checks.json", result)
    print(json.dumps(result, indent=2))
