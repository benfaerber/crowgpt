"""Symmetric comparisons, using no lag between calls or individual labels as features."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]
sys.path.insert(0, str(HERE.parent / "0343-voice-check"))

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score


def differences(x, y):
    return [np.abs(x - y), np.minimum(x, y), np.maximum(x, y)]


def microphones(data, a, b):
    assert np.array_equal(data["channels"][a], data["channels"][b])
    n = data["channels"][a]
    valid = n[:, None] > np.arange(4)
    change = data["db"][a] - data["db"][b]
    centered_change = (change - (change.sum(1) / n)[:, None]) * valid
    level = np.max(np.where(valid, data["db"][a], -np.inf), axis=1)
    level_b = np.max(np.where(valid, data["db"][b], -np.inf), axis=1)
    blocks = [
        np.sqrt(np.sum(centered_change**2, axis=1) / n),
        np.ptp(centered_change, axis=1),
        data["mic"][a] != data["mic"][b],
        *differences(level, level_b),
    ]
    # The two microphones of a recorder are on a common clock. Never
    # compare absolute delay across different recorders or dates.
    gcc = data["gcc"]
    delta = np.abs(gcc[a, ::2] - gcc[b, ::2])
    confidence = np.minimum(gcc[a, 1::2], gcc[b, 1::2])
    best = np.argmax(confidence, axis=1)
    ix = np.arange(len(n))
    valid2 = valid[:, ::2]
    balance = np.abs(change[:, ::2] - change[:, 1::2])
    for array in (delta, confidence, balance, delta * confidence):
        blocks.extend(
            [array[ix, best], np.max(array, axis=1), np.min(np.where(valid2, array, np.inf), axis=1)]
        )
    return np.column_stack(blocks)


def comparison(x, y):
    return [
        np.abs(x - y).mean(1),
        np.sqrt(np.square(x - y).mean(1)),
        (x * y).sum(1) / np.maximum(np.linalg.norm(x, axis=1) * np.linalg.norm(y, axis=1), 1e-10),
    ]


def call_shape(data, a, b):
    duration = np.log((data["end"] - data["start"]) / 1e6)
    blocks = differences(duration[a], duration[b])
    for feature in [data["ear"], data["spectrum"], *np.split(data["spectrum"], 5, axis=1)]:
        blocks.extend(comparison(feature[a], feature[b]))
    return np.column_stack(blocks)


def cues(data, a, b):
    mono, spatial = call_shape(data, a, b), microphones(data, a, b)
    return {"shape": mono, "spatial": spatial, "both": np.column_stack([mono, spatial])}


def fit(x, y, test):
    model = HistGradientBoostingClassifier(
        max_iter=100,
        max_leaf_nodes=7,
        learning_rate=0.07,
        min_samples_leaf=15,
        l2_regularization=1,
        random_state=350,
        early_stopping=False,
    )
    model.fit(x, y)
    return model.predict_proba(test)[:, 1]


def evaluate(y, prob):
    report = {"n": len(y), "switch": int(y.sum())}
    if y.any() and not y.all():
        report["auc"] = float(roc_auc_score(y, prob))
        report["ap"] = float(average_precision_score(y, prob))
    for threshold in (0.5, 0.8):
        predicted = prob >= threshold
        tp = int((y & predicted).sum())
        report[str(threshold)] = {
            "tp": tp,
            "fp": int((~y & predicted).sum()),
            "precision": float(tp / predicted.sum()) if predicted.any() else None,
            "recall": float(tp / y.sum()) if y.any() else None,
        }
    return report
