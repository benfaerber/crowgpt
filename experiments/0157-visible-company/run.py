"""Use independent video tracks to define company during three sound pulses."""

import json
import pickle
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / d) for d in ["0156-solo-and-exchange", "0129-dense-video-index"]
]
from common import DATA, contrast, metrics, paired, scan
from corpus import Corpus
from labels import PriorLabels
from prompts import WHICH_ANIMAL, PromptBank
from tracks import BirdsInView, ClipIndex, Tracker

OUT = DATA / HERE.name
AUDIO = DATA / "0126-video-summon-call"


def count(bin_counts):
    if len(bin_counts) < 3 or bin_counts.min() < 1:
        return None
    p = (bin_counts >= 2).mean()
    return 1 if p >= 0.8 else 0 if p <= 0.2 else None


def read(job):
    rid, rows = job
    clip = clips.get(rid)
    if clip is None:
        return []
    s = ClipIndex.of(clip.key)
    if s is None or not s.readable:
        return []
    tracks = Tracker(0.6, 3).tracks(s)
    n = BirdsInView(s, tracks).per_frame
    tax = {}
    if len(s.crop_det):
        tax = dict(zip(s.crop_det, bank.answer(WHICH_ANIMAL, s.crop_taxonomic)[:, 0]))
    close = [
        v
        for v in tracks
        if (q := [tax[i] for i in v.detections if i in tax]) and np.mean(q) >= 0.5
    ]
    species = BirdsInView(s, close).per_frame
    out = []
    for _, _, _, t, x, labels, z, _ in rows:
        ticks = [t - x[8] - x[1], t - x[8], t]
        a, b = s.span(ticks[0] / 100, t / 100 + 0.14)
        if b > s.frames or b - a < 3 or s.cuts[a:b].any():
            continue
        c = count(n[a:b])
        matched = count(species[a:b])
        f = ticks[0] / 100
        u = t / 100 + 0.14
        windows = [
            w for w in audio[rid]["windows"] if w["start_s"] < u and w["end_s"] > f
        ]
        covered = all(
            any(
                w["start_s"] <= i / 100 + 0.08 < w["end_s"] and w["corvus_conf"] >= 0.25
                for w in windows
            )
            for i in ticks
        )
        crowd = max([w["p_several"] for w in windows] or [-1])
        strength = max([w["corvus_conf"] for w in windows] or [0])
        prior = [
            raw for anchor, raw in blind[clip.key] if f - 0.35 <= anchor <= u + 0.35
        ]
        label = prior[0] if prior and len(set(prior)) == 1 else None
        out.append(
            {
                "rid": rid,
                "who": clip.uploader,
                "held": clip.held_out,
                "condition": c,
                "strict": matched is not None and matched == c,
                "covered": covered,
                "crowd": crowd,
                "confidence": strength,
                "near": label,
                "values": metrics(z, ticks),
                "quiet": bool(labels[0]),
                "start": f,
                "stop": u,
                "level": float(z[:, 1].mean()),
                "ordinal": int(x[0]),
            }
        )
    return out


def extract():
    global clips, audio, blind, bank
    corpus = Corpus.load()
    clips = {
        r["key"]: corpus.by_video[r["video"]]
        for r in json.loads((AUDIO / "manifest.json").read_text())
        if r["video"] in corpus.by_video
    }
    audio = {
        r["key"]: r for r in json.loads((AUDIO / "audio_records.json").read_text())
    }
    blind = defaultdict(list)
    for s in PriorLabels(corpus).sightings:
        if s.clean and s.crow_count is not None and s.t_call is not None:
            blind[s.clip.key].append((s.t_call, s.crow_count))
    bank = PromptBank()
    jobs = defaultdict(list)
    for row in pickle.loads((DATA / "0154-hearing-a-pause/features.pkl").read_bytes()):
        if row[0] == "video":
            jobs[row[1]].append(row)
    total = []
    with (
        scan.Run("0157 visible birds", ["track"]).stage("track") as stage,
        ProcessPoolExecutor(7) as pool,
    ):
        for i, rows in enumerate(pool.map(read, jobs.items(), chunksize=5), 1):
            total.extend(rows)
            if i % 50 == 0 or i == len(jobs):
                stage.update(i, len(jobs))
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "observations.json").write_text(json.dumps(total))
    return total


def changes(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["rid"]].append(r)
    out = []
    for g in groups.values():
        for c in (0, 1):
            pairs = [
                (a, b)
                for a in g
                for b in g
                if a["condition"] == c
                and b["condition"] != c
                and 0 <= b["start"] - a["stop"] <= 8
                and abs(a["level"] - b["level"]) <= 6
            ]
            if pairs:
                a, b = min(pairs, key=lambda pair: pair[1]["start"] - pair[0]["stop"])
                out.extend([a, b])
    return out


def main():
    allrows = (
        extract()
        if "--extract" in sys.argv
        else json.loads((OUT / "observations.json").read_text())
    )
    rows = [r for r in allrows if r["condition"] is not None]
    clean = [r for r in rows if r["covered"]]
    checks = defaultdict(list)
    for r in rows:
        if r["near"] is not None:
            checks[r["rid"]].append(r)
    counted = Counter()
    for g in checks.values():
        labels = {r["near"] for r in g}
        if len(labels) == 1:
            counted[
                str(g[0]["near"])
                + " vs "
                + str(1 + int(np.mean([r["condition"] for r in g]) >= 0.5))
            ] += 1
    coded = [
        r | {"condition": int(r["near"] == "2+")}
        for r in allrows
        if r["near"] in ["1", "2+"]
    ]
    out = {
        "joined": len(allrows),
        "valid": len(rows),
        "blind_counts": counted,
        "blind": contrast(coded),
    }
    for key, sub in [
        ("dev", [r for r in rows if not r["held"]]),
        ("test", [r for r in rows if r["held"]]),
        ("all", rows),
        ("covered", clean),
        ("low_crowd", [r for r in clean if r["crowd"] < 0.583]),
        ("corvid", [r for r in clean if r["strict"]]),
        ("position3", [r for r in rows if r["ordinal"] == 3]),
        ("similar_level", [r for r in rows if r["values"][2] < 4]),
    ]:
        out[key] = contrast(sub)
    out["within_clip"] = paired(rows, "rid")
    out["within_uploader"] = paired(rows)
    out["change"] = paired(changes(rows), "rid")
    out["covered_change"] = paired(changes(clean), "rid")
    print(len(allrows), len(rows), counted)
    for key, r in out.items():
        if isinstance(r, dict):
            print(
                key,
                r.get("contributors", r.get("groups")),
                r.get("delta", {}).get("shape"),
            )
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
