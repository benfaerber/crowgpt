import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recruits as r  # isort: skip

from itertools import permutations, product

import numpy as np


def test_two_sided_order_condition_keeps_original():
    n = np.array([[2, 7, 6], [7, 5, 3], [5, 7, 5]])
    order = np.array([[1, 2, 3], [3, 2, 1], [1, 2, 3]])
    v = r.paired(n, order, np.zeros(3))
    assert v["free"]["rank"]["n"] == 8 and v["free"]["rank"]["p"] == 0.75
    assert v["same_slots"]["rank"]["n"] == 3
    assert v["same_early_counts"]["rank"]["n"] == 3
    assert r.contrast(n[:, 2] - n[:, 0])["rank"] == 0.5


def test_three_arms_against_direct_global_permutations():
    n = np.array([[2, 7, 6], [7, 5, 3], [5, 7, 5]])
    obs = np.sum([r.stats(row) for row in n], axis=0)
    all_obs = np.array(
        [
            np.sum([r.stats(z) for z in rows], axis=0)
            for rows in product(*(permutations(row) for row in n))
        ]
    )
    t = r.three_arm(n)
    for k, key in enumerate(r.STATS):
        assert t[key]["n"] == 216 and t[key]["at_least"] == sum(all_obs[:, k] >= obs[k])
        assert t[key]["mean"] == 0


def test_calendar_condition_keeps_actual_response_sequences():
    order = np.array([[1, 2, 3], [2, 3, 1], [3, 1, 2], [3, 1, 2]])
    counts = np.array([[9, 1, 4], [7, 6, 11], [1, 8, 1], [0, 5, 6]])
    x = r.schedules(counts, order, np.zeros(4))
    # For each visit position the average outcome is equally available to every site.
    c = np.array([[9, 1, 4], [11, 7, 6], [8, 1, 1], [5, 6, 0]])
    assert x["total"]["n"] == 12
    v = c.mean(0)
    target = sum(v[late - 1] - v[early - 1] for early, _, late in order)
    assert x["total"]["mean"] == target
    assert x["total"]["observed"] == 4 - 9 + 11 - 7 + 1 - 1 + 6


def test_remove_exact_additive_visit_effect():
    order = np.array(list(permutations([1, 2, 3])))
    n = 3 * order + np.arange(6)[:, None] + [0, 2, 8]
    assert np.allclose(r.order_adjusted(n, order, np.zeros(6)), [2, 8])
    assert r.order_adjusted(n[:1], order[:1], np.zeros(1)) is None
