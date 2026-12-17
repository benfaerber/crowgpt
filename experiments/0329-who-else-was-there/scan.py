"""Scan the recordings of observers with two or more checklists: BirdNET
embeddings, species scores and levels per 3 s window, in 0119's format.

    nice -n 10 pipelines/representation/.venv-birdnet/bin/python \
        experiments/0329-who-else-was-there/scan.py

Reads no checklist. Recordings 0119 already scanned are reused where they lie.
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from importlib import util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE = DATA / "experiments" / "0329-who-else-was-there"
WINDOWS = CACHE / "windows"
EARLIER_WINDOWS = DATA / "experiments" / "0119-call-consequences" / "windows"
LONGEST_S = 300
WORKERS = 4

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402


def earlier_scanner():
    path = REPO / "experiments" / "0119-do-calls-predict-what-happens-next" / "scan.py"
    spec = util.spec_from_file_location("scan_0119", path)
    module = util.module_from_spec(spec)
    sys.modules["scan_0119"] = module
    spec.loader.exec_module(module)
    module.WINDOWS = WINDOWS
    return module


SCANNER = earlier_scanner()


class Catalogue:
    QUERY = """
        SELECT id, file_path, content_sha256,
               json_extract(raw, '$.userId'), json_extract(raw, '$.ebirdChecklistId')
        FROM recordings
        WHERE source = 'macaulay' AND slug = 'american-crow' AND downloaded = 1
        ORDER BY id
    """

    def __init__(self, database: Path):
        self.database = database

    def recordings(self) -> list[dict]:
        connection = sqlite3.connect(f"file:{self.database}?mode=ro", uri=True)
        rows = connection.execute(self.QUERY).fetchall()
        connection.close()
        outings: dict[str, set[str]] = {}
        for _, _, _, observer, checklist in rows:
            if checklist:
                outings.setdefault(observer, set()).add(checklist)
        kept, hashes = [], set()
        for recording, raw_path, sha, observer, checklist in rows:
            path = SCANNER.resolve_audio_path(raw_path)
            if not checklist or len(outings[observer]) < 2 or path is None or sha and sha in hashes:
                continue
            hashes.add(sha)
            kept.append({"id": recording, "path": str(path), "observer": observer, "checklist": checklist})
        return kept


def opening(recording: int, path: str) -> str:
    """The path itself, or a copy of its first five minutes if it is longer."""
    seconds = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if not seconds or float(seconds) <= LONGEST_S:
        return path
    cut = CACHE / "openings" / f"r{recording}.wav"
    if not cut.exists():
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-t", str(LONGEST_S), "-i", path, "-ac", "1", str(cut)], check=True,
        )
    return str(cut)


def scan(recording: int, path: str) -> tuple[int, str | None]:
    try:
        return recording, SCANNER._scan_one((f"r{recording}", recording, opening(recording, path)))[1]
    except Exception as error:  # noqa: BLE001
        return recording, str(error)[:160]


def main() -> None:
    WINDOWS.mkdir(parents=True, exist_ok=True)
    (CACHE / "openings").mkdir(exist_ok=True)
    recordings = Catalogue(DATA / "corvid.db").recordings()
    (CACHE / "catalogue.json").write_text(json.dumps(recordings))
    todo = [
        row for row in recordings
        if not any((folder / f"r{row['id']}.npz").exists() for folder in (WINDOWS, EARLIER_WINDOWS))
    ][: int(os.environ.get("LIMIT", 0)) or None]
    print(f"{len(recordings)} recordings, {len(todo)} to scan", flush=True)
    failures = {}
    run = Run("0329 crow window scan", ["scan"])
    with run.stage("scan") as stage, ProcessPoolExecutor(WORKERS, initializer=SCANNER._init_worker) as pool:
        futures = [pool.submit(scan, row["id"], row["path"]) for row in todo]
        for done, future in enumerate(as_completed(futures), 1):
            recording, error = future.result()
            if error:
                failures[recording] = error
            if done % 10 == 0 or done == len(todo):
                stage.update(done, len(todo), extra=f"{len(failures)} failed")
    (CACHE / "scan-failures.json").write_text(json.dumps(failures, indent=1))
    print(f"{len(failures)} failed")


if __name__ == "__main__":
    main()
