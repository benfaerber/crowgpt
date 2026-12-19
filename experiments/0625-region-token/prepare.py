"""Reserve people and sites before training. Only aggregate counts leave data/."""

import json
import sqlite3
import sys
from collections import Counter, defaultdict
from contextlib import closing

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neighbors import BallTree

from crowgpt.channel import ChannelBuckets
from crowgpt.progress import Run
from crowgpt.region import REGIONS, SPECIES, Regions, region
from study import (
    ARMS, DATABASE, DESCRIPTORS, HERE, MICS, N_CLUSTERS, N_PINS, PLACES, SEED, SPLIT,
    TOKENS, WORK, digest, records, write,
)

sys.path.insert(0, str(HERE.parent / "0331-regional-voices"))
from hexvoices import Recordings  # noqa: E402
from catalogue import Catalogue, normalise  # noqa: E402
from measure import extracted  # noqa: E402

KM = 6371.0
BUFFER_KM = 0.2


def reserve(table):
    """Whole 0326 people, first fold for judging, first subfold for checks."""
    label = np.array([REGIONS.index(region(a, b)) for a, b in zip(table.lat, table.lng)])
    folds = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=SEED)
    _, held = next(folds.split(table.ids, label, table.person))
    teach, check = next(folds.split(table.ids[held], label[held], table.person[held]))
    train, test = held[teach], held[check]
    assert not set(table.person[train]) & set(table.person[test])
    return train, test


def location(row):
    lat, lng = row["lat"], row["lng"]
    if lng is None and row["raw"]:
        lng = (json.loads(row["raw"]) or {}).get("lon")
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        return None
    if -90 <= lat <= 90 and -180 <= lng <= 180:
        return lat, lng
    return None


def group_name(key):
    fields = key.split("|")
    if len(fields) >= 3 and fields[1] in ("rec", "rec-day"):
        return normalise(fields[2])
    return None


class Exclusions:
    """Run the reserved people through the entire catalogue, including other species."""

    def __init__(self, table, held):
        people = set(table.person[held])
        joined = Catalogue().recordings
        by_id = {r.id: r for r in joined}
        assert all(by_id[table.ids[j]].person == table.person[j] for j in held)
        relatives = [r for r in joined if r.person in people]
        self.names = {n for r in relatives for n in r.name.split("|")}
        accounts = {r.account for r in relatives}
        reserved = {r.id for r in relatives}
        cut = extracted()
        traces = {cut[i]["sha"] for i in reserved if i in cut and cut[i].get("sha")}
        self.by_ref = defaultdict(set)
        self.lookup = {}
        coordinates = []
        refs = []
        query = """SELECT id, source, source_ref, recordist, recordist_id, lat, lng, raw,
                          content_sha256 FROM recordings"""
        with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            rows = list(db.execute(query))
        hashes = {r["content_sha256"] for r in rows if r["id"] in reserved and r["content_sha256"]}
        for r in rows:
            rid, ref = r["id"], str(r["source_ref"])
            self.lookup[rid] = ref
            reasons = self.by_ref[ref]
            if rid in reserved:
                reasons.add("joined_person")
            if normalise(r["recordist"]) in self.names:
                reasons.add("name")
            if r["recordist_id"] and f'{r["source"]}:{r["recordist_id"]}' in accounts:
                reasons.add("account")
            if r["content_sha256"] in hashes or cut.get(rid, {}).get("sha") in traces:
                reasons.add("audio_copy")
            point = location(r)
            if point:
                coordinates.append(point)
                refs.append(ref)
        tree = BallTree(np.radians(np.c_[table.lat[held], table.lng[held]]), metric="haversine")
        distances = tree.query(np.radians(coordinates), k=1)[0][:, 0] * KM
        self.nearest = {}
        for d, ref in zip(distances, refs):
            self.nearest[ref] = min(self.nearest.get(ref, np.inf), float(d))
            if d <= BUFFER_KM:
                self.by_ref[ref].add("site")

    def reasons(self, row):
        reasons = set(self.by_ref.get(row["recording_id"], {"no_catalogue_entry"}))
        if group_name(row["group_key"]) in self.names:
            reasons.add("index_name")
        return reasons

    def screen(self, split, places):
        rows = list(records(split))
        rejected = set()
        tally = Counter()
        for row in rows:
            reasons = self.reasons(row)
            if reasons:
                rejected.add(row["group_key"])
                tally.update(reasons)
        keep = [r for r in rows if r["group_key"] not in rejected]
        remaining = {r["recording_id"] for r in keep}
        overlaps = Counter(reason for r in keep for reason in self.reasons(r))
        assert not overlaps
        nearest = min(self.nearest[ref] for ref in remaining if ref in self.nearest)
        assert nearest > BUFFER_KM
        crows = [r for r in keep if r["species"] == SPECIES]
        counts = Counter(places.assign(r["recording_id"]) for r in crows)
        report = {
            "before": len(rows), "after": len(keep), "dropped_groups": len(rejected),
            "exclusions_nonexclusive": dict(tally), "overlaps_after": dict(overlaps),
            "closest_known_site_km": round(nearest, 5),
            "recordings_without_mapped_site": len(remaining - self.nearest.keys()),
            "american_crow": len(crows), "by_region": {a: counts[a] for a in ARMS},
        }
        return keep, report


def fit_pins(train, places):
    """Only train centroids. Missing spectra do not turn cluster zero into a mixture."""
    with np.load(DESCRIPTORS) as arrays:
        quiet = dict(zip(arrays["ids"].tolist(), arrays["quiet"]))
    refs = {r["recording_id"] for r in train}
    described = {ref: [quiet[ref]] for ref in refs if ref in quiet}
    buckets = ChannelBuckets(fallback="channel-unknown").fit(described, n_buckets=N_CLUSTERS, seed=SEED)
    for ref in sorted(quiet.keys() - refs):
        buckets.mapping[ref] = buckets.nearest(quiet[ref])
    buckets.save(MICS)
    support = defaultdict(lambda: defaultdict(set))
    for row in train:
        if row["species"] == SPECIES:
            ref = row["recording_id"]
            support[buckets.assign(ref)][places.assign(ref)].add(ref)
    counts = {name: {a: len(support[name][a]) for a in ARMS}
              for name in buckets.names if name != buckets.fallback}
    pins = sorted(counts, key=lambda c: (-min(counts[c].values()), c))[:N_PINS]
    assert len(pins) == N_PINS and min(min(counts[p].values()) for p in pins) > 0
    return pins, {
        "training_recordings": len(refs), "described_training_recordings": len(described),
        "clusters": N_CLUSTERS, "pinned_training_recordings": {p: counts[p] for p in pins},
    }


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    run = Run("0625 independent split", ["hold out people", "screen groups", "microphones"])
    with run.stage("hold out people") as stage:
        places = Regions.from_catalogue(DATABASE)
        places.save(PLACES)
        table = Recordings()
        teach, check = reserve(table)
        exclusions = Exclusions(table, np.r_[teach, check])
        notes = {}
        split = {}
        for name, idx in (("teach", teach), ("check", check)):
            labels = Counter(region(table.lat[i], table.lng[i]) for i in idx)
            notes[name] = {"people": len(set(table.person[idx])), "recordings": len(idx),
                           "by_region": dict(labels)}
            split[name] = table.ids[idx].tolist()
            for i in idx:
                assert places.assign(exclusions.lookup[table.ids[i]]) == region(table.lat[i], table.lng[i])
        split["real_check"] = {exclusions.lookup[table.ids[i]]: int(table.ids[i]) for i in check}
        stage.say(f"{len(teach)} judge training recordings, {len(check)} to check it")
    with run.stage("screen groups") as stage:
        retained = {}
        for i, name in enumerate(("train", "val", "test"), 1):
            retained[name], notes[name] = exclusions.screen(name, places)
            split[name] = sorted({r["group_key"] for r in retained[name]})
            stage.update(i, 3)
        for name in ("val", "test"):
            assert not set(split["train"]) & set(split[name])
        train = retained["train"]
        assert not set(split["real_check"]) & {r["recording_id"] for r in train}
    with run.stage("microphones") as stage:
        split["pins"], notes["channels"] = fit_pins(train, places)
        split["inputs"] = {path.name: digest(path) for path in [
            PLACES, MICS, TOKENS / "manifest.json", *(TOKENS / f"{s}.jsonl" for s in retained)
        ]}
        write(SPLIT, split)
        notes["split_sha256"] = digest(SPLIT)
        write(HERE / "counts.json", notes)
        stage.say("Pinned " + ", ".join(split["pins"]))
        print(json.dumps(notes, indent=2))


if __name__ == "__main__":
    main()
