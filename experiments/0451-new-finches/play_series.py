"""Verify series labels and the actual sounds. Keep first delay distinct from all calls."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0415-which-bird-is-listening")]
import listener_id as li  # isort: skip

import os
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np

DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()

import csv
import hashlib
import io
import re
import tarfile

import soundfile as sf

SOURCE = DATA / "research" / "outside-recognizing-partners"
ARCHIVE = {
    "m_f_latencies_data": "2a6f2d0e0266b7fec796c4af9e40625fd71da0fec0c3b24422e6234b6fb728a9",
    "m_f_n_calls_data": "862aef0f2511b707faecbe64cf6625c1a38dba4422c27ebb106a372d18693ff5",
    "wav_files_playback": "8241003d05b68aef89c8d3ca1f9b32079084a1eb85511f62e55797e8c7b253d3",
}
RELATIONS = ("mate", "familiar", "unfamiliar")
NAMES = ("distance", "stack", "hat", "tet", "kackle")
TYPES = {"female": (*NAMES, "song"), "male": NAMES}
PAIRS = (1, 2, 5, 8, 9, 11)
WINDOWS = ("full", "first", "last")
__all__ = ["DATA", "HERE", "PAIRS", "RELATIONS", "TYPES", "WINDOWS", "Series", "li", "read"]


@dataclass(frozen=True)
class Series:
    sex: str
    listener: int
    day: int
    kind: str
    relation: str
    speaker: int
    files: tuple
    audience: str
    order: int
    position: int
    reported: float
    times: dict


def members(buf):
    with tarfile.open(fileobj=io.BytesIO(buf)) as z:
        for f in z:
            if f.isfile() and "._" not in f.name:
                yield f.name, z.extractfile(f).read()


def contents(name):
    buf = (SOURCE / (name + ".tar")).read_bytes()
    if hashlib.sha256(buf).hexdigest() != ARCHIVE[name]:
        raise ValueError("Verify study files")
    return members(buf)


def tabular(name):
    return {
        f: list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))
        for f, b in contents(name)
        if f.endswith(".csv")
    }


def parse_id(s):
    m = re.fullmatch(r"(male|female)([0-9]+)", s)
    assert m and int(m[2]) in PAIRS
    return m[1], PAIRS.index(int(m[2]))


def waveforms():
    groups = defaultdict(list)
    ignored = 0
    duration = []
    seen = {}
    rel = {"m": "mate", "f": "familiar", "uf": "unfamiliar"}
    for sub, b in contents("wav_files_playback"):
        if not sub.endswith(".tar"):
            continue
        for f, buf in members(b):
            if not f.lower().endswith(".wav"):
                continue
            name = f.split("/")[0]
            parts = Path(f).stem.split("_")
            if parts[0] not in rel:
                ignored += 1
                continue
            sex, i = parse_id(name)
            other = "mal" if sex == "female" else "fem"
            assert parts[1].startswith(other)
            j = PAIRS.index(int(parts[1].removeprefix(other)))
            kind = parts[2]
            relation = rel[parts[0]]
            assert (i == j) == (relation == "mate") and kind in TYPES[sex]
            x, sr = sf.read(io.BytesIO(buf), dtype="float32")
            assert sr == 44100 and x.ndim == 1 and np.isfinite(x).all() and x.std() > 0
            h = hashlib.sha256(x.tobytes()).hexdigest()
            assert seen.setdefault(h, (sex, j, kind)) == (sex, j, kind)
            groups[sex, i, kind, relation].append((j, h))
            duration.append(len(x))
    selected = {}
    bundles = {}
    for k, vals in groups.items():
        sex, _, kind, _ = k
        (j,) = {v[0] for v in vals}
        hashes = tuple(sorted(v[1] for v in vals))
        assert len(vals) == len(set(hashes)) == 3
        selected[k] = (j, hashes)
        assert bundles.setdefault((sex, j, kind), hashes) == hashes
    used = Counter(h for j, h in selected.values())
    assert len(selected) == 192 and len(bundles) == len(used) == 63 and len(seen) == 189
    return selected, {
        "sets": len(used),
        "waveforms": len(seen),
        "combinations": len(selected),
        "listeners_per_set": dict(Counter(used.values())),
        "unlabeled_waves": ignored,
        "length_samples": [min(duration), max(duration)],
    }


def read():
    waves, audit = waveforms()
    counts = tabular("m_f_n_calls_data")["ncalls_male_female.csv"]
    latency = tabular("m_f_latencies_data")
    full = {}
    skip = []
    for r in counts:
        sex, i = parse_id(r["id"])
        assert r["sex"] == sex[0] and int(r["couple"]) == PAIRS[i]
        day = int(r["trial"])
        k = sex, i, r["pb_type"], r["familiarity"], day
        assert k not in full and day in (1, 2) and k[2] in TYPES[sex] and k[3] in RELATIONS
        if r["total"] == "NA":
            assert r["pb_order"] == "NA"
            skip.append(k)
        else:
            assert k[:-1] in waves and float(r["total"]) >= 0
            full[k] = r
    assert len(full) == 383 and len(skip) == len(set(skip)) == 13 and not set(skip) & set(full)
    delays = {k: {w: [] for w in WINDOWS} for k in full}
    censored = Counter()
    mismatch = Counter()
    for fname, rows in sorted(latency.items()):
        key = "first" if "first30" in fname else "last" if "last30" in fname else "full"
        for r in rows:
            sex, i = parse_id(r["id"])
            k = sex, i, r["pb_type"], r["familiarity"], int(r["trial"].removeprefix("trial"))
            assert k in full
            for col in ("pb_cluster", "pb_order", "familiarity_order", "audience"):
                if r[col] != full[k][col]:
                    mismatch[key, col] += 1
            delay = round(1e6 * float(r["latency"]))
            assert delay >= 0
            if delay > 1500000:
                assert key == "last"
                censored[key] += 1
            else:
                delays[k][key].append(delay)
    assert mismatch == Counter({("first", "familiarity_order"): 6})
    audit["order_conflicts_first"] = mismatch["first", "familiarity_order"]
    series = []
    audience = {}
    for k, r in sorted(full.items()):
        sex, i, kind, relation, day = k
        speaker, files = waves[k[:-1]]
        ts = {w: np.asarray(v, dtype=int) for w, v in delays[k].items()}
        assert len(ts["full"]) <= 300
        assert audience.setdefault((sex, i, day), r["audience"]) == r["audience"]
        series.append(
            Series(
                sex,
                i,
                day,
                kind,
                relation,
                speaker,
                files,
                r["audience"],
                int(r["pb_order"]),
                int(r["familiarity_order"]),
                float(r["total"]),
                ts,
            )
        )
    for sex, kinds in TYPES.items():
        for i in range(6):
            assert audience[sex, i, 1] != audience[sex, i, 2]
            for t in [1, 2]:
                orders = [s.order for s in series if s.sex == sex and s.listener == i and s.day == t]
                assert sorted(orders) == list(range(1, len(orders) + 1))
                for kind in kinds:
                    block = sorted(
                        (s.order, s.position)
                        for s in series
                        if (s.sex, s.listener, s.day, s.kind) == (sex, i, t, kind)
                    )
                    if block:
                        assert block == [(block[0][0] + k, k + 1) for k in range(len(block))]
    audit.update(
        {
            "played": len(series),
            "omitted": len(skip),
            "fractional_totals": sum(not s.reported.is_integer() for s in series),
            "empty_full": sum(not len(s.times["full"]) for s in series),
            "zero_totals": sum(s.reported == 0 for s in series),
            "exceeds_limit": dict(censored),
            "audiences": len(set(audience.values())),
            "latencies": {w: sum(len(s.times[w]) for s in series) for w in WINDOWS},
            "part_outside_full": {
                w: sum(sum((Counter(s.times[w]) - Counter(s.times["full"])).values()) for s in series)
                for w in ("first", "last")
            },
            "max_series": {w: max(len(s.times[w]) for s in series) for w in WINDOWS},
        }
    )
    assert audit["latencies"]["full"] == 26206
    return series, audit
