"""One-to-one event matching after the predictions have been saved."""

from stream import SECOND  # isort: skip

from collections import Counter

import numpy as np


def assign(pred, marks):
    """Smallest start error first, then largest IoU, then original order."""
    choices = []
    labels = np.array([m.start for m in marks])
    for k, (a, b) in enumerate(pred):
        low, high = np.searchsorted(labels, [a - 100000, a + 100001])
        for j in range(low, high):
            m = marks[j]
            overlap = min(m.end, b) - max(m.start, a)
            union = max(m.end, b) - min(m.start, a)
            if m.call and overlap * 4 >= union:
                choices.append((abs(m.start - a), -overlap / union, k, j))
    result = np.full(len(pred), -1, dtype=int)
    taken = set()
    for _, _, i, j in sorted(choices):
        if j not in taken and result[i] < 0:
            taken.add(j)
            result[i] = j
    return result


def failure(a, b, marks):
    active = [m for m in marks if m.start < b and a < m.end]
    if any(m.call for m in active):
        return "overlap_or_duplicate"
    if any(m.song for m in active):
        return "song"
    for k in ("Pls", "Inc", "Ignore"):
        if any(m.name == k for m in active):
            return {"Pls": "chorus", "Inc": "unknown", "Ignore": "unreviewed"}[k]
    return "no_overlap_with_annotation"


def totals(hits, detected, ref):
    return {
        "ref": int(ref),
        "proposals": int(detected),
        "matches": int(hits),
        "precision": hits / detected if detected else None,
        "recall": hits / ref if ref else None,
        "f1": 2 * hits / (ref + detected) if ref + detected else None,
    }


def check(g, files, part):
    errors = Counter()
    true = np.full(len(part["stem"]), -1, dtype=int)
    start = np.full(len(true), -1, dtype=np.int64)
    ref = 0
    by_file = []
    for stem, events in sorted(files.items()):
        ii = np.flatnonzero(part["stem"] == stem)
        spans = np.column_stack([part["start"][ii], part["end"][ii]])
        mapped = assign(spans, events)
        n = sum(m.call for m in events)
        ref += n
        for k, j in zip(ii, mapped):
            if j >= 0:
                true[k] = g.names.index(events[j].name)
                start[k] = events[j].start
            else:
                errors[failure(part["start"][k], part["end"][k], events)] += 1
        by_file.append(totals(int(np.sum(mapped >= 0)), len(ii), n))
    assigned = true >= 0
    hit = int(assigned.sum())
    assert sum(errors.values()) + hit == len(true)
    jitter = (part["start"][assigned] - start[assigned]) / SECOND
    result = totals(hit, len(true), ref)
    result.update(
        {
            "errors": dict(errors),
            "by_file": by_file,
            "onset_error_seconds": np.quantile(jitter, [0.1, 0.5, 0.9]).tolist(),
            "median_abs_error_seconds": float(np.median(np.abs(jitter))),
        }
    )
    return result, true, start
