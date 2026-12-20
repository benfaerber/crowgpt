"""Balance first-play order and return two pairs on swapped sides."""

from collections import Counter

import numpy as np

from .draw import PRIMARY, RATE, REGIONS
from .references import SEED

QUESTION = (
    "Which clip sounds more like a real American Crow? Listen for the voice, "
    "timing and background. Use the real reference as a guide. "
    "Choose “They are the same” if you hear no difference in naturalness."
)
TOTAL = PRIMARY + 6


def filename(row):
    # The player fetches by name. Keep a model, region or recording out of the URL.
    return row["sha256"][:24] + ".wav"


def trial(kind, anchor, left, right, reverse, **facts):
    (a, first), (b, second) = (right, left) if reverse else (left, right)
    for arm, row in (left, right):
        if arm != "real":
            facts[arm] = {"seconds": row["samples"] / RATE, "seed": row["seed"]}
    return {"block": 0, "kind": kind, "anchor_clip": filename(anchor),
            "first_clip": filename(first), "second_clip": filename(second),
            "first_arm": a, "second_arm": b, "facts": facts}


def swap(original):
    other = dict(original, kind="repeat")
    for suffix in ("arm", "clip"):
        first, second = f"first_{suffix}", f"second_{suffix}"
        other[first], other[second] = original[second], original[first]
    return other


def schedule(draws, reals):
    rng = np.random.default_rng(SEED)
    # For each region assign a 2:1 split or its reverse, balanced overall.
    extra = set(rng.permutation(REGIONS)[:len(REGIONS) // 2])
    sides = {r: list(rng.permutation([True, False, r in extra])) for r in REGIONS}
    pairs = []
    def sorted_arm(name):
        return sorted(draws[name][:PRIMARY], key=lambda d: d["samples"])

    for n, (a, b) in enumerate(zip(sorted_arm("candidate"), sorted_arm("crowgpt2"), strict=True)):
        region = a["region"]
        pairs.append(trial("compare", reals[n], ("candidate", a), ("crowgpt2", b),
                           sides[region].pop(), pair=n, region=region))
    for n, arm in enumerate(["candidate", "crowgpt2"]):
        for i in range(2):
            j = PRIMARY + n * 2 + i
            pairs.append(trial("catch", reals[j], ("real", reals[j + 4]),
                               (arm, draws[arm][PRIMARY + i]), i == 1))

    # Sample from early comparisons and bring them back well apart.
    while True:
        rng.shuffle(pairs)
        early = [p for p in pairs[:8] if p["kind"] == "compare"]
        if len({p["first_arm"] for p in early}) == 2:
            break
    repeats = []
    for arm in ("candidate", "crowgpt2"):
        choices = [p for p in early if p["first_arm"] == arm]
        repeats.append(swap(choices[rng.integers(len(choices))]))
    rng.shuffle(repeats)
    for pos in sorted(rng.choice(np.arange(16, TOTAL), 2, replace=False)):
        pairs.insert(int(pos), repeats.pop())
    return pairs


def validate(trials):
    """Check the realised design before there is a pool to grade."""
    originals = {t["facts"]["pair"]: (i, t) for i, t in enumerate(trials)
                 if t["kind"] == "compare"}
    if (Counter(t["kind"] for t in trials) != {"compare": PRIMARY, "catch": 4, "repeat": 2}
            or len(originals) != PRIMARY or any(t["block"] != 0 for t in trials)):
        raise ValueError("Wrong trial counts")
    orders = Counter((t["facts"]["region"], t["first_arm"]) for _, t in originals.values())
    if (sum(orders[r, "candidate"] for r in REGIONS) != PRIMARY // 2
            or any(sorted([orders[r, "candidate"], orders[r, "crowgpt2"]]) != [1, 2]
                   for r in REGIONS)):
        raise ValueError("Unbalanced presentation")
    catches = [(t["first_arm"], t["second_arm"]) for t in trials if t["kind"] == "catch"]
    if set(catches) != {("real", "candidate"), ("candidate", "real"),
                        ("real", "crowgpt2"), ("crowgpt2", "real")}:
        raise ValueError("Unbalanced controls")
    used, repeated = set(), set()
    for i, t in enumerate(trials):
        if t["kind"] == "repeat":
            pos, original = originals[t["facts"]["pair"]]
            if i - pos < 9 or t != swap(original):
                raise ValueError("Invalid repeat")
            repeated.add(t["first_arm"])
            continue
        for role in ("anchor_clip", "first_clip", "second_clip"):
            if t[role] in used:
                raise ValueError("Unexpected repeat of audio")
            used.add(t[role])
    if repeated != {"candidate", "crowgpt2"}:
        raise ValueError("Unbalanced repeats")
    return used
