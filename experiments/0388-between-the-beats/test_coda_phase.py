import importlib.util

import coda_phase as ph
import codas as c
import numpy as np


def simulation():
    spec = importlib.util.spec_from_file_location("pulse_sim", c.HERE / "run.py")
    code = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(code)
    return code


def train(k, t):
    return tuple(c.Call(float(i), 0.6, k, (0.3, 0.3)) for i in t)


def test_direction():
    t = np.arange(6) * 4
    b = c.Bout(1, "a", 3, {1: train(1, t), 2: train(2, t + 1)})
    p = list(ph.sample(b))
    assert len(p) == 6 and sorted(a.u for a in p) == [0.25] * 3 + [0.75] * 3
    assert abs(ph.vectors(p)[1, 3] - 1j) < 1e-10


def test_breaks():
    t = np.arange(4) * 4
    b = c.Bout(1, "a", 3, {1: train(1, t), 2: train(2, t + 2)})
    assert ph.summary(list(ph.sample(b)), 1)["pooled"] == -1
    row = list(b.voices[1])
    row[0] = c.Call(0, 0.6, 1, (0.3, 0.3), False)
    assert len(list(ph.sample(c.Bout(1, "a", 3, {1: row, 2: train(2, t + 2)})))) == 1


def test_simulation_matches_brute_force():
    code = simulation()
    rng = np.random.default_rng(66)
    a, b = [rng.uniform(2, 8, (40, 20)).cumsum(1) for _ in range(2)]
    x, n = code.coupled_sample(a, b, 55)
    for i, (u, v) in enumerate(zip(a, b, strict=True)):
        h = c.Bout(1, "test", i, {1: train(1, u[u <= 55]), 2: train(2, v[v <= 55])})
        samples = [p for p in ph.sample(h) if p.direction == 1]
        assert len(samples) == n[i]
        assert abs(x[i] - sum(ph.vector(p).real for p in samples)) < 1e-10


def test_sign_flips():
    x = c.evidence([1] * 5, 42)
    assert x["p"] == 1 / 32 and x["ci"] == [1.0, 1.0]
