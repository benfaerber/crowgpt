"""Prepare, test and register one private listening pool, or report after reveal."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf

from crowgpt.pool import claim_bouts
from crowgpt.progress import Run
from fieldserver.core.paths import database_path
from fieldserver.stores.listening import ListeningStore

from draw import BASE, CHANNEL, HERE, RATE, REGIONS, ROOT, SLOTS, WORK, digest, save
from references import CLIPS, NAME, N_REALS
from schedule import QUESTION, TOTAL, filename, schedule, validate
from score import read_results

PAYLOAD = WORK / "pool.json"
SERVER = ROOT / "fieldserver"
PYTHON = SERVER / ".venv/bin/python"


def verify_draws(draws):
    """The first long enough draw per slot, without cross-region retries."""
    for arm, base in BASE.items():
        rows = draws[arm]
        if len(rows) != SLOTS:
            raise ValueError("Wait for both sets of draws")
        for slot, row in enumerate(rows):
            attempts = row["attempts"]
            first = base + slot * 100
            if (row["slot"] != slot or row["samples"] < RATE or len(attempts) > 100
                    or row["samples"] != attempts[-1]["samples"]
                    or row["seed"] != attempts[-1]["seed"]
                    or any(a["samples"] >= RATE for a in attempts[:-1])
                    or any(a["seed"] != first + i for i, a in enumerate(attempts))):
                raise ValueError("Wrong draw or retry sequence")
            expected = REGIONS[slot % len(REGIONS)] if arm == "candidate" else None
            if row.get("region") != expected or row.get("channel") != (CHANNEL if expected else None):
                raise ValueError("Wrong conditioning")


def check_audio(folder, rows):
    if {p.name for p in folder.iterdir()} != {filename(row) for row in rows}:
        raise ValueError("Unexpected files in the listening directory")
    for row in rows:
        path = folder / filename(row)
        with sf.SoundFile(path) as wav:
            if (wav.samplerate, wav.channels, wav.subtype, wav.frames) != (
                    RATE, 1, "PCM_16", row["samples"]):
                raise ValueError("WAV format or length changed")
            if not np.isclose(np.abs(wav.read()).max(), .95, atol=1/32768):
                raise ValueError("Unexpected audio peak")
        if digest(path) != row["sha256"]:
            raise ValueError("Audio differs from the original draw")


def prepare(store):
    draws = json.loads((WORK / "draws.json").read_text())
    verify_draws(draws["rows"])
    refs = json.loads((WORK / "references.json").read_text())
    if sorted(refs["prior_pools"]) != sorted(p["name"] for p in store.pools()):
        raise ValueError("The pool list changed. Recheck reference reservations.")
    reals = refs["rows"]
    if (len(reals) != N_REALS or len({r["group"] for r in reals}) != N_REALS
            or min(row["samples"] for row in reals) < 2 * RATE):
        raise ValueError("Invalid reference groups")
    trials = schedule(draws["rows"], reals)
    used = validate(trials)
    rows = reals + [r for arm in draws["rows"].values() for r in arm]
    if {filename(r) for r in rows} != used:
        raise ValueError("The schedule omitted or added audio")
    CLIPS.parent.mkdir(parents=True, exist_ok=True)
    if not CLIPS.exists():
        with TemporaryDirectory(dir=CLIPS.parent) as tmp:
            staging = Path(tmp) / "audio"
            staging.mkdir()
            for row in rows:
                shutil.copyfile(WORK / row["file"], staging / filename(row))
            check_audio(staging, rows)
            staging.rename(CLIPS)
    check_audio(CLIPS, rows)
    payload = {
        "name": NAME, "clip_dir": str(CLIPS), "question": QUESTION, "trials": trials,
        "dose_size": TOTAL, "reveal_at": TOTAL,
        "spec": {"experiment": "0626", "recipe": draws["recipe"],
                 "reference_ledger": digest(WORK / "references.json"),
                 "draw_ledger": digest(WORK / "draws.json"),
                 "plan": digest(HERE / "PLAN.md")},
    }
    if PAYLOAD.exists() and json.loads(PAYLOAD.read_text()) != payload:
        raise ValueError("Frozen local pool differs")
    save(PAYLOAD, payload)
    return reals


def register(db, store):
    run = Run("0626 register listening pool", ["assemble", "scratch API", "register"])
    with run.stage("assemble") as stage:
        reals = prepare(store)
        stage.update(1, 1, "checked audio and pairings")
    with run.stage("scratch API") as stage:
        subprocess.run([PYTHON, HERE / "preflight.py", PAYLOAD], check=True)
        stage.update(1, 1)
    with run.stage("register") as stage:
        if store.pool_by_name(NAME):
            raise ValueError("Pool already registered")
        claim_bouts(CLIPS.parent, NAME, [r["index"] for r in reals],
                    [r["recording"] for r in reals])
        subprocess.run([PYTHON, SERVER / "tools/register_pool.py", PAYLOAD,
                        "--db", db], check=True)
        pool = store.pool_by_name(NAME)
        if (pool["spec"] != json.loads(PAYLOAD.read_text())["spec"]
                or pool["reveal_at"] != TOTAL or pool["trials"] != TOTAL
                or pool["dose_size"] != TOTAL or Path(pool["clip_dir"]) != CLIPS):
            raise ValueError("Registration differs from the plan")
        stage.update(1, 1, f"pool {pool['id']} ready")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["register", "status", "score"])
    action = parser.parse_args().action
    db = database_path().resolve(strict=True)
    store = ListeningStore(db)
    pool = store.pool_by_name(NAME)
    if action == "register" and not pool:
        register(db, store)
        pool = store.pool_by_name(NAME)
    if not pool:
        raise SystemExit("No registered pool")
    print(f"{NAME} /listen/?pool={pool['id']}   {pool['answered']}/{pool['trials']}")
    if action == "score":
        result = read_results(store)
        if result.get("status") != "pending":
            save(HERE / "results.json", result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
