"""Reserve real American Crow recordings in the test sets of both generators."""

import hashlib
import json
import sqlite3
from contextlib import closing

import numpy as np

from crowgpt.pool import spent_recordings
from crowgpt.progress import Run
from crowgpt.tokens import BoutStore
from fieldserver.core.paths import database_path

from draw import PRIMARY, RATE, ROOT, SPECIES, TRAIN, WORK, digest, save, wav

NAME = "region-0626"
SEED = 626
N_REALS = PRIMARY + 8  # references for the originals and catches, plus four real options
DATA = ROOT / "data/crowgpt"
SPLIT = ROOT / "data/experiments/0625-region-token/split.json"
RESULTS = ROOT / "crowgpt/results"
POOLS = RESULTS / "listening-pools"
CLIPS = POOLS / NAME / "clips"


def prior_use(store, db):
    """Read the reservation ledgers and pool specifications, never partial grades."""
    recordings = spent_recordings(RESULTS / "listening", POOLS)
    groups = set()
    old = None
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        specs = conn.execute("SELECT name, spec FROM listening_pools ORDER BY id").fetchall()
    for name, raw in specs:
        if name == NAME:
            raise RuntimeError("Pool already registered. Do not redraw its references.")
        spec = json.loads(raw or "{}")
        if spec.get("anchor_groups"):
            groups.update(spec["anchor_groups"])
            continue
        if name in {"churn-spread-0053", "scrape-v3-0064"}:
            if old is None:
                old = BoutStore(DATA / "bouts")
            source = old
        elif name.startswith(("longctx-", "dust-", "voice-")):
            source = store
        else:
            raise ValueError(f"Cannot identify the real recordings in {name}")
        indices = spec.get("anchor_bouts") or spec["bout_of"].values()
        for i in indices:
            row = source.index[i]
            groups.add(row["group_key"])
            recordings.add(str(row["recording_id"]))
    # A previously heard recording also retires its entire recording day.
    groups.update(r["group_key"] for r in store.index if str(r["recording_id"]) in recordings)
    return groups, [name for name, _ in specs]


def token_rows(split, inputs):
    folder = DATA / "tokens-6s"
    records = folder / f"{split}.jsonl"
    if digest(records) != inputs[records.name]:
        raise ValueError("Token split has changed since 0625")
    prefix = json.loads((folder / "manifest.json").read_text())["prefix_len"]
    tokens = np.memmap(folder / f"{split}.u16", mode="r", dtype=np.uint16)
    with records.open() as f:
        for line in f:
            row = json.loads(line)
            start = row["start"]
            codes = tokens[start + prefix:start + row["length"] - 1]
            yield row, codes


def common_test(store, stage):
    """Refuse exact training copies, including those filed under different keys."""
    if digest(SPLIT) != json.loads(TRAIN.read_text())["split_sha256"]:
        raise ValueError("Region split has changed")
    split = json.loads(SPLIT.read_text())
    groups = set(split["test"]) - set(split["train"])
    seen = set()
    for row, codes in token_rows("train", split["inputs"]):
        groups.discard(row["group_key"])
        # Include augmented offsets, just as the 0625 validation correction did.
        seen.add(hashlib.sha256(codes).digest())
    stage.update(1, 2)
    indices = store.split(seed=0)["test"]
    test = token_rows("test", split["inputs"])
    for i, (row, codes) in zip(indices, test, strict=True):
        bout = store.index[i]
        if not row["canonical"] or any(row[k] != bout[k] for k in ("recording_id", "group_key")):
            raise ValueError("Bout order differs from the test set")
        if hashlib.sha256(codes).digest() in seen:
            groups.discard(row["group_key"])
    stage.update(2, 2)
    return indices, groups


def choose(index, indices, allowed, n=N_REALS):
    groups = set(allowed)
    chosen = []
    for i in np.random.default_rng(SEED).permutation(indices):
        row = index[i]
        if (row["species"] == SPECIES and row["n_samples"] >= 2 * RATE
                and row["group_key"] in groups):
            chosen.append(int(i))
            groups.remove(row["group_key"])
            if len(chosen) == n:
                return chosen
    raise ValueError("Too few unheard test groups")


def main():
    run = Run("0626 held-out references", ["prior pools", "test split", "prepare"])
    with run.stage("prior pools") as stage:
        WORK.mkdir(parents=True, exist_ok=True)
        store = BoutStore(DATA / "bouts-6s")
        excluded, pools = prior_use(store, database_path())
        stage.update(1, 1, f"excluded groups from {len(pools)} pools and prior sittings")
    with run.stage("test split") as stage:
        indices, groups = common_test(store, stage)
    with run.stage("prepare") as stage:
        rows = []
        chosen = choose(store.index, indices, groups - excluded)
        for j, i in enumerate(chosen):
            row = store.index[i]
            path = WORK / f"real-{j:02}.wav"
            wav(path, store.audio(row))
            rows.append({"index": i, "group": row["group_key"],
                         "recording": str(row["recording_id"]), "file": path.name,
                         "sha256": digest(path), "samples": row["n_samples"]})
            stage.update(j + 1, N_REALS)
        if len({r["recording"] for r in rows}) != N_REALS:
            raise ValueError("Repeated real recording")
        save(WORK / "references.json", {"prior_pools": pools, "rows": rows})
        print(f"{len(rows)} separate groups reserved after checking {len(pools)} pools.")


if __name__ == "__main__":
    main()
