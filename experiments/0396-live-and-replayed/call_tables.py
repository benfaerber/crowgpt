"""Keep only current-call measurements. Recover sorted continuous timelines."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "crowgpt" / "src")]
from crowgpt.progress import Run  # isort: skip

import csv
import hashlib
import io
import re
import xml.etree.ElementTree as et
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

SOURCE = ROOT / "data" / "research" / "outside-dyadic-timing"
CACHE = ROOT / "data" / HERE.relative_to(ROOT)
EVENTS = SOURCE / "events.zip"
CHECK = {
    "design.xlsx": "a7bb638bd5cf5f219a552a3e22f9e596f5d419bd39e074222a3d60afc96771fc",
    "events.zip": "95b4a6b15ea16133cab74de7aaf20fe1f01c1c11c16daac15041ddf1aefa5aaa",
}
FEATURES = [
    "duration",
    "yin_mean",
    "yin_std",
    "yin_med",
    "yin_slope",
    "yin_unpitched",
    "f0_mean",
    "f0_std",
    "f0_med",
    "f0_slope",
    "attack",
    "flat_time",
    "deriv",
    "inh",
    "flat",
    "cen",
    "dis",
    "ent",
    "roll",
    "tri",
    "strong",
    "comp",
    "cont_max",
    "cont_mean",
]
S = 1_000_000


def check(source=SOURCE):
    for filename, expected in CHECK.items():
        h = hashlib.sha256()
        with (source / filename).open("rb") as f:
            while block := f.read(4 * 1024**2):
                h.update(block)
        if h.hexdigest() != expected:
            raise ValueError(filename)


def sheets(file):
    z = zipfile.ZipFile(file)

    def read(path):
        return et.fromstring(z.read("xl/" + path))

    tabs = [i.get("name") for i in read("workbook.xml").findall(".//{*}sheet")]
    strings = (
        ["".join(e.text or "" for e in item.findall(".//{*}t")) for item in read("sharedStrings.xml")]
        if "xl/sharedStrings.xml" in z.namelist()
        else []
    )
    groups = {}
    for j, name in enumerate(tabs, 1):
        rows = []
        for row in read(f"worksheets/sheet{j}.xml").findall(".//{*}row"):
            values = {}
            for c in row.findall("{*}c"):
                v = c.findtext("{*}v")
                if c.get("t") == "inlineStr":
                    v = "".join(s.text or "" for s in c.findall(".//{*}t"))
                if v:
                    values[re.sub("[0-9]", "", c.get("r"))] = strings[int(v)] if c.get("t") == "s" else v
            if values:
                rows.append(values)
        groups[name] = rows
    return groups


def number(s):
    return np.nan if s.strip().lower() in ("", "na", "nan", "none", "null") else float(s)


def flag(s):
    if s.lower() in ("1", "true", "t", "1.0"):
        return True
    if s.lower() in ("0", "false", "f", "0.0"):
        return False
    raise ValueError(s)


def columns(f):
    """Separate release IDs and quality fields from input features."""
    rows = csv.reader(f)
    head = next(rows)
    keys = (
        "start_time_sec_since_light",
        "end_time_sec_since_light",
        "day_number",
        "next_call_latency",
        "previous_call_latency",
    )
    flags = ("previous_call_missing_data", "next_call_missing_data")
    indices = [head.index(k) for k in keys]
    missing = [head.index(k) for k in flags]
    caller, partner = head.index("caller_id"), head.index("partner_id")
    sound = [head.index(k) if k in head else -1 for k in FEATURES]
    onset = []
    sides = []
    calls = []
    marks = []
    labels = []
    features = []
    kind = head.index("calls") if "calls" in head else -1
    for row in rows:
        if not row:
            continue
        assert len(row) == len(head)
        onset.append([number(row[k]) for k in indices])
        marks.append([flag(row[k]) for k in missing])
        sides.append(row[caller].strip())
        calls.append(row[partner].strip())
        labels.append(row[kind] if kind >= 0 else "")
        features.append([number(row[k]) if k >= 0 else np.nan for k in sound])
    return {
        "timing": np.asarray(onset),
        "missing": np.asarray(marks),
        "caller": np.asarray(sides),
        "partner": np.asarray(calls),
        "features": np.asarray(features),
        "label": np.asarray(labels),
    }


def split(d):
    """Sort within day, merge identical same-side onsets, propagate any gap flag."""
    times = d["timing"]
    assert np.isfinite(times[:, :3]).all()
    t = np.rint(times[:, 0] * S).astype(np.int64)
    day = times[:, 2].astype(np.int64)
    assert np.all(day == times[:, 2])
    names = sorted(set(d["caller"]) | set(d["partner"]))
    assert len(names) == 2 and np.all(d["caller"] != d["partner"]), names
    side = (d["caller"] == names[1]).astype(np.int8)
    order = np.lexsort((side, t, day))
    first = np.flatnonzero(np.r_[True, (np.diff(t[order]) != 0) | (np.diff(day[order]) != 0)])
    gaps = np.logical_or.reduceat(d["missing"][order], first, axis=0)
    index = np.repeat(np.arange(len(first)), np.diff(np.r_[first, len(t)]))
    # Both sides may start at the same instant.
    keep = np.r_[True, (np.diff(index) != 0) | (np.diff(side[order]) != 0)]
    rows = order[keep]
    i = order[first]
    delta = np.diff(t[i]) / S
    same = np.diff(day[i]) == 0
    breaks = (~same) | gaps[:-1, 1] | gaps[1:, 0]
    segment = np.r_[0, np.cumsum(breaks)][index[keep]]
    # Diagnostic only. Never score from the release's next/previous-call features.
    mismatch = same & (
        (np.abs(times[i[:-1], 3] - delta) > 2e-6) | (np.abs(times[i[1:], 4] - delta) > 2e-6)
    )
    return {
        "t": t[rows],
        "end": np.rint(times[rows, 1] * S).astype(np.int64),
        "day": day[rows],
        "side": side[rows],
        "segment": segment,
        "features": d["features"][rows],
        "label": d["label"][rows],
        "names": np.asarray(names),
        "rows": np.array(len(order)),
        "mismatch": np.array(mismatch.sum()),
        "input_row": rows,
        "gaps": np.array(np.sum(same & breaks)),
    }


def save_one(name, cache=CACHE):
    filename = cache / (Path(name).stem + ".npz")
    with zipfile.ZipFile(EVENTS) as z, z.open(name) as raw:
        events = split(columns(io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")))
    tmp = filename.with_suffix(".partial.npz")
    np.savez_compressed(tmp, **events)
    tmp.replace(filename)
    return len(events["t"])


def members(z):
    files = [
        name
        for name in z.namelist()
        if re.fullmatch(
            r"[^/]+/call_latencies_(natural|metronome|random|OneSided|interactive)_[0-9]+\.csv", name
        )
    ]
    assert len({Path(k).name for k in files}) == len(files)
    return sorted(files)


def main():
    run = Run("0396 Read continuous finch sessions", ["verify", "parse"])
    CACHE.mkdir(parents=True, exist_ok=True)
    with run.stage("verify") as stage:
        check()
        with zipfile.ZipFile(EVENTS) as z:
            files = members(z)
        stage.update(1, 1)
    with run.stage("parse") as stage:
        total = 0
        with ProcessPoolExecutor(5) as pool:
            jobs = {pool.submit(save_one, k): k for k in files}
            for i, job in enumerate(as_completed(jobs)):
                try:
                    total += job.result()
                except Exception as exc:
                    raise RuntimeError(jobs[job]) from exc
                stage.update(i + 1, len(jobs))
    print(len(files), "sessions", total, "calls")


if __name__ == "__main__":
    main()
