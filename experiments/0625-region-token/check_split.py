"""Check the reserved audio against training using token bytes, independently of names."""

import hashlib
import json
import sqlite3
from collections import Counter, defaultdict, deque
from contextlib import closing

import numpy as np

from crowgpt.judge import NgramIndex
from crowgpt.progress import Run
from crowgpt.region import SPECIES
from describe import BOUTS
from memorisation import CACHE, K, exact_hits
from study import DATABASE, HERE, SPLIT, TOKENS, digest, records, split_info, write

N = 16


def main():
    run = Run("0625 audio overlap across splits", ["read", "check bytes"])
    with run.stage("read") as stage:
        split = split_info()
        assert json.loads((CACHE / "reference.json").read_text())["split_hash"] == digest(SPLIT)
        with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as db:
            refs = {i: str(r) for i, r in db.execute("SELECT id, source_ref FROM recordings")}
        known = {refs[i]: name for name in ("teach", "check") for i in split[name]}
        samples = defaultdict(deque)
        for line in (BOUTS / "index.jsonl").open():
            item = json.loads(line)
            samples[item["recording_id"], item["group_key"]].append(item)
        train, query, which = [], [], []
        train_bouts, query_bouts = [], []
        manifest = json.loads((TOKENS / "manifest.json").read_text())
        for name in ("train", "val", "test"):
            members = set(split[name])
            stream = np.memmap(TOKENS / f"{name}.u16", mode="r", dtype=np.uint16)
            for r in records(name):
                group, ref, start = r["group_key"], r["recording_id"], r["start"]
                bout = samples[ref, group].popleft()
                seq = np.asarray(stream[start + manifest["prefix_len"]:start + r["length"] - 1])
                assert (bout["n_samples"] + 319) // 320 * K == len(seq)
                if name == "train" and group in members:
                    assert ref not in known
                    train.append(seq)
                    train_bouts.append(bout)
                elif ref in known or (name in ("test", "val") and group in members and r["species"] == SPECIES):
                    query.append(seq)
                    query_bouts.append(bout)
                    which.append(known.get(ref, name))
        stage.say(f"{len(train):,} retained, {len(query):,} judge and test")
    with run.stage("check bytes") as stage:
        index = NgramIndex(K)
        index.tables[N] = np.load(CACHE / f"all_codebooks-{N}.npy", mmap_mode="r")
        found = defaultdict(list)
        shards = {}
        fingerprints = {hashlib.sha256(s).digest() for s in train}
        whole = {i for i, seq in enumerate(query) if hashlib.sha256(seq).digest() in fingerprints}
        copies = {query_bouts[i]["group_key"] for i in whole}

        def audio(bout, frame):
            species = bout["species"]
            if species not in shards:
                shards[species] = np.memmap(BOUTS / f"{species}.i16", mode="r", dtype=np.int16)
            a = bout["sample_offset"]
            whole = shards[species][a:a + bout["n_samples"]].astype(float)
            clip = whole[frame * 320:(frame + N) * 320]
            return np.max(np.abs(clip)) / max(np.max(np.abs(whole)), 1)

        def inspect(i, offset, ref, other_offset):
            a, b = query_bouts[i], train_bouts[ref]
            peak_x = audio(a, offset)
            peak_y = audio(b, other_offset)
            found[which[i]].append((i, peak_x, peak_y, len(set(query[i][offset * K:(offset + N) * K:K]))))

        hits = exact_hits(index, train, query, N, on_match=inspect)
        counts = Counter(which[i] for i in hits)
        eligible = Counter(k for k, seq in zip(which, query) if len(seq) >= K * N)
        report = {}
        for name in ("teach", "check", "val", "test"):
            matches = found[name]
            once = {i for i in whole if which[i] == name}
            report[name] = {
                "bouts": which.count(name), "eligible": eligible[name], "hits": counts[name],
                "whole_identical_streams": len(once),
                "whole_identical_groups": len({query_bouts[i]["group_key"] for i in once}),
                "matched_windows": len(matches),
                "highest_matched_relative_peak": round(max((x for _, x, _, _ in matches), default=0), 6),
                "matched_windows_with_varying_coarse_code": sum(int(n > 1) for _, _, _, n in matches),
            }
        kept = [seq for i, seq in enumerate(query)
                if which[i] == "test" and query_bouts[i]["group_key"] not in copies]
        coarse = NgramIndex(K, 1)
        coarse.tables[N] = np.load(CACHE / f"codebook_0-{N}.npy", mmap_mode="r")
        report["test_without_duplicate_groups"] = {
            "n": len(kept), "coarse_overlap": coarse.hit_rate(kept),
        }
        write(HERE / "split_check.json", report)
        stage.say(f"16-frame exact matches in {dict(counts)}")
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
