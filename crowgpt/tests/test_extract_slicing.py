"""Slice ownership in extraction: every bout lands exactly once.

The slicing exists because whole-file loading OOM-killed the pool on the
2026-08 scrape's multi-hour recordings. Its quiet failure mode is at the
edges: a bout in the overlap belongs to two loaded spans, and either both
keep it (a duplicate in the corpus, invisible) or neither does (a lost call,
also invisible). Ownership is by global midpoint against `own_until`; these
pin that rule and the global/local time split.
"""
import numpy as np
import pytest

from crowgpt import extract
from crowgpt.extract import _keepable
from crowgpt.segment import ANALYSIS_SR

META = {"species": "american-crow", "recording_id": "r1",
        "group_key": "g1", "quality": None}


@pytest.fixture(autouse=True)
def conf():
    old = dict(extract.CONF)
    extract.CONF.update({"CROW_MIN_CONF": 0.1})
    yield
    extract.CONF.clear()
    extract.CONF.update(old)


def _span_with_burst(at_sec, seconds=6.0, burst=0.4):
    t = np.arange(int(seconds * ANALYSIS_SR)) / ANALYSIS_SR
    y = np.random.default_rng(0).normal(0, 0.001, t.size).astype(np.float32)
    lo = int(at_sec * ANALYSIS_SR)
    hi = lo + int(burst * ANALYSIS_SR)
    y[lo:hi] += (0.6 * np.sin(2 * np.pi * 2000 * t[: hi - lo])).astype(np.float32)
    return y


def _grid(seconds, window=3.0):
    return np.ones(max(1, int(seconds // window))), window


def test_bout_times_are_global(conf):
    y = _span_with_burst(2.0)
    grid, window = _grid(6.0)
    part = _keepable(y, ANALYSIS_SR, grid, window, META, offset=900.0)
    assert len(part["kept"]) == 1
    assert 901.5 < part["kept"][0]["start_sec"] < 902.5


def test_a_bout_past_own_until_is_left_for_the_next_slice(conf):
    y = _span_with_burst(4.0)          # global midpoint ~904.2
    grid, window = _grid(6.0)
    part = _keepable(y, ANALYSIS_SR, grid, window, META,
                     offset=900.0, own_until=904.0)
    assert part["kept"] == []
    # and it was not counted as dropped — the next slice owns it whole
    assert part["dropped_conf"] == 0 and part["dropped_tail"] == 0


def test_the_owning_slice_keeps_that_same_bout(conf):
    # The next slice starts at 904 with 5 s of lead-in overlap from 899.
    y = _span_with_burst(5.0)          # local 5.0 = global 904.2 from offset 899.2
    grid, window = _grid(6.0)
    part = _keepable(y, ANALYSIS_SR, grid, window, META,
                     offset=899.2, own_until=float("inf"))
    assert len(part["kept"]) == 1
    assert 904.0 < part["kept"][0]["start_sec"] < 905.0


def test_tail_trim_judges_global_time(conf):
    y = _span_with_burst(2.0)
    grid, window = _grid(6.0)
    part = _keepable(y, ANALYSIS_SR, grid, window, META,
                     offset=900.0, tail_cut=901.0)
    assert part["kept"] == [] and part["dropped_tail"] == 1


def test_analyse_sliced_keeps_boundary_bouts_whole_and_once(conf, tmp_path, monkeypatch):
    """End-to-end check on _analyse_sliced across a real slice boundary."""
    import soundfile as sf

    duration = 14.0
    t = np.arange(int(duration * ANALYSIS_SR)) / ANALYSIS_SR
    y = np.random.default_rng(0).normal(0, 0.001, t.size).astype(np.float32)
    # Place one bout inside slice 0 (2.5..2.9s, midpoint 2.7s < 6.0s) and one
    # straddling the boundary itself (5.85..6.25s, midpoint 6.05s >= 6.0s).
    for at_sec in (2.5, 5.85):
        lo = int(at_sec * ANALYSIS_SR)
        hi = lo + int(0.4 * ANALYSIS_SR)
        y[lo:hi] += (0.6 * np.sin(2 * np.pi * 2000 * t[: hi - lo])).astype(np.float32)
    wav = tmp_path / "long.wav"
    sf.write(str(wav), y, ANALYSIS_SR, subtype="PCM_16")

    monkeypatch.setattr(extract, "SLICE_SEC", 6.0)
    monkeypatch.setattr(extract, "SLICE_OVERLAP_SEC", 2.0)
    monkeypatch.setattr(extract, "_crow_grid", lambda _p, dur: (np.ones(max(1, int(np.ceil(dur / 3.0)))), 3.0))

    result = extract._analyse_sliced(str(wav), duration, META)
    starts = [b["start_sec"] for b in result["kept"]]
    assert len(starts) == 2, f"expected 2 boundary bouts kept once each, got {starts}"
    assert all(b["dur_sec"] >= 0.35 for b in result["kept"])
