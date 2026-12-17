"""Fetch the eBird checklists named in worklist.json (see worklist.py).

    EBIRD_API_KEY must be set in the environment. Resumes where it stopped.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE = DATA / "experiments" / "0329-who-else-was-there"
CHECKLISTS = CACHE / "checklists"
WORKLIST = CACHE / "worklist.json"
ALREADY_CACHED = DATA / "experiments" / "0116-checklist-posture" / "checklists"

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402


class KeyRejected(RuntimeError):
    pass


class ChecklistStore:
    def __init__(self, folder: Path, cached_elsewhere: Path):
        self.folder = folder
        self.cached_elsewhere = cached_elsewhere
        folder.mkdir(parents=True, exist_ok=True)

    def adopt_cached(self) -> None:
        for path in self.cached_elsewhere.glob("*.json"):
            if not self.has(path.stem):
                self.save(path.stem, json.loads(path.read_text()))

    def has(self, checklist: str) -> bool:
        return (self.folder / f"{checklist}.json").exists()

    def save(self, checklist: str, payload: dict) -> None:
        payload.pop("userDisplayName", None)
        partial = self.folder / f"{checklist}.partial"
        partial.write_text(json.dumps(payload, ensure_ascii=False))
        partial.rename(self.folder / f"{checklist}.json")


class EbirdClient:
    URL = "https://api.ebird.org/v2/product/checklist/view/{}"

    def __init__(self, key: str, pause_s: float):
        self.key = key
        self.pause_s = pause_s

    def checklist(self, checklist: str) -> dict:
        request = urllib.request.Request(
            self.URL.format(checklist),
            headers={"X-eBirdApiToken": self.key, "User-Agent": "checklist-research/1.0"},
        )
        for wait_s in (30, 120, 600, None):
            time.sleep(self.pause_s)
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    return json.load(response)
            except urllib.error.HTTPError as error:
                if error.code in (401, 403):
                    raise KeyRejected(f"eBird refused the key (HTTP {error.code})") from error
                if error.code != 429 and error.code < 500 or wait_s is None:
                    raise
                wait_s = max(wait_s, self._asked_to_wait(error))
            except (urllib.error.URLError, TimeoutError):
                if wait_s is None:
                    raise
            time.sleep(wait_s)
        raise AssertionError("unreachable")

    @staticmethod
    def _asked_to_wait(error: urllib.error.HTTPError) -> int:
        asked = error.headers.get("Retry-After", "")
        return int(asked) if asked.isdigit() else 0


class Fetch:
    def __init__(self, client: EbirdClient, store: ChecklistStore):
        self.client = client
        self.store = store
        self.failures: dict[str, str] = {}

    def run(self, checklists: list[str]) -> None:
        todo = [checklist for checklist in checklists if not self.store.has(checklist)]
        progress = Run("0329 eBird checklists", ["fetch"])
        with progress.stage("fetch") as stage:
            for done, checklist in enumerate(todo, 1):
                try:
                    self.store.save(checklist, self.client.checklist(checklist))
                except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
                    self.failures[checklist] = str(error)[:120]
                if done % 20 == 0 or done == len(todo):
                    stage.update(done, len(todo), extra=f"{len(self.failures)} failed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--pause", type=float, default=0.4)
    parser.add_argument("--dry-run", action="store_true")
    options = parser.parse_args()

    store = ChecklistStore(CHECKLISTS, ALREADY_CACHED)
    store.adopt_cached()
    checklists = json.loads(WORKLIST.read_text())[: options.limit]
    missing = sum(not store.has(checklist) for checklist in checklists)
    print(f"{len(checklists)} checklists, {missing} still to fetch")
    if options.dry_run:
        return
    key = os.environ.get("EBIRD_API_KEY")
    if not key:
        raise SystemExit("Set EBIRD_API_KEY in the environment first.")
    fetch = Fetch(EbirdClient(key, options.pause), store)
    fetch.run(checklists)
    (CACHE / "failures.json").write_text(json.dumps(fetch.failures, indent=1))
    print(f"{len(fetch.failures)} failed")


if __name__ == "__main__":
    main()
