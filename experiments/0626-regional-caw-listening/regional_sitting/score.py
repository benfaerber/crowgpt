"""Read only a complete sitting. A positive score always favours the region model."""

from collections import Counter

import numpy as np

from .draw import REGIONS
from .references import NAME, SEED
from .schedule import TOTAL, validate


def signed(row, arm):
    return row["grade_for_first"] * (1 if row["first_arm"] == arm else -1)


def analyse(rows):
    fields = ("block", "kind", "anchor_clip", "first_clip", "second_clip",
              "first_arm", "second_arm", "facts")
    validate([{k: row[k] for k in fields} for row in rows])
    originals, checks, repeats = {}, [], []
    by_region = {r: [] for r in REGIONS}
    for row in rows:
        facts = row["facts"]
        if row["kind"] == "catch":
            checks.append(signed(row, "real"))
        elif row["kind"] == "compare":
            grade = signed(row, "candidate")
            originals[facts["pair"]] = grade
            by_region[facts["region"]].append(grade)
        else:
            repeats.append((originals[facts["pair"]], signed(row, "candidate")))

    scores = np.array(list(by_region.values()))
    rng = np.random.default_rng(SEED)
    draws = np.stack([rng.choice(region, (10_000, 3)) for region in scores], axis=1)
    interval = np.quantile(draws.mean(axis=(1, 2)), [.025, .975])
    mean = float(scores.mean())
    wins, ties, losses = (int(np.sum(expr)) for expr in (scores > 0, scores == 0, scores < 0))
    real_wins = sum(g > 0 for g in checks)
    reversed_winner = sum(a * b < 0 for a, b in repeats)
    verdict = "inconclusive"
    if real_wins >= 3 and reversed_winner < 2:
        if mean >= 0 and wins >= losses:
            verdict = "supports considering the experimental option"
        elif mean <= -0.5:
            verdict = "hold back"
    return {
        "pool": NAME, "originals": len(originals),
        "regional_wins": wins, "ties": ties, "crowgpt2_wins": losses,
        "signed_counts": {str(g): int((scores == g).sum()) for g in range(-2, 3)},
        "mean": mean, "interval_95": interval.tolist(),
        "controls": {"real_wins": real_wins, "ties": checks.count(0),
                     "generated_wins": sum(g < 0 for g in checks)},
        "repeats": {"same_preference_including_ties": sum(
            int(np.sign(a) == np.sign(b)) for a, b in repeats),
            "reversals": reversed_winner, "exact_grade": sum(a == b for a, b in repeats)},
        "tags_on_original_pairs": dict(Counter(
            tag for row in rows if row["kind"] == "compare" for tag in row["defects"])),
        "verdict": verdict,
    }


def read_results(store):
    pool = store.pool_by_name(NAME)
    if not pool:
        raise ValueError("Pool not yet registered")
    if pool["reveal_at"] != TOTAL or pool["trials"] != TOTAL:
        raise ValueError("Pool does not match the planned reveal rule")
    if not pool["can_reveal"] or pool["answered"] != TOTAL:
        return {"pool": NAME, "answered": pool["answered"], "needed": TOTAL,
                "status": "pending"}
    return analyse(store.rows(pool["id"]))
