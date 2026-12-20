"""Decode the untouched check people's pre-existing canonical bouts on CPU."""

import json

import numpy as np
import torch

from crowgpt.progress import Run
from crowgpt.region import SPECIES
from crowgpt.tokens import codec_from_manifest
from study import SPLIT, TOKENS, WORK, digest, records, split_info

BATCH = 32


def main():
    torch.set_num_threads(8)
    with Run("0625 decode real check", ["decode"]).stage("decode") as stage:
        check = split_info()["real_check"]
        folder = WORK / "real"
        folder.mkdir(exist_ok=True)
        manifest = json.loads((TOKENS / "manifest.json").read_text())
        batches = []
        for split in ("train", "val", "test"):
            rows = [r for r in records(split)
                    if r["species"] == SPECIES and r["recording_id"] in check]
            batches.extend((split, rows[i:i + BATCH]) for i in range(0, len(rows), BATCH))
        total = sum(len(rows) for _, rows in batches)
        stage.update(0, total)
        codec = codec_from_manifest(manifest, device="cpu", decoder_state="finetuned")
        data = {s: np.memmap(TOKENS / f"{s}.u16", mode="r", dtype=np.uint16)
                for s in ("train", "val", "test")}
        done, split_hash = 0, digest(SPLIT)
        for i, (split, rows) in enumerate(batches):
            target = folder / f"{i:04d}.npz"
            ids = [check[r["recording_id"]] for r in rows]
            audio = []
            for r in rows:
                start = r["start"]
                flat = data[split][start + manifest["prefix_len"]:start + r["length"] - 1]
                assert len(flat) % codec.n_codebooks == 0
                codes = codec.unflatten(flat)
                assert codes.min() >= 0 and codes.max() < 1024
                audio.append(codec.decode(torch.from_numpy(codes))[0])
            with target.with_suffix(".tmp").open("wb") as f:
                np.savez(f, ids=ids, audio=np.concatenate(audio), lengths=list(map(len, audio)),
                         split_hash=split_hash)
            target.with_suffix(".tmp").replace(target)
            done += len(rows)
            stage.update(done, total)
        print(total, "real American Crow bouts from", len(check), "possible recordings")


if __name__ == "__main__":
    main()
