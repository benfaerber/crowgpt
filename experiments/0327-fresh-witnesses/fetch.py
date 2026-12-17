"""Fetch the labelled recordings that are not on disk, with the project's crawler.

The crawler gets its own DATA_DIR, so the corpus database is never written. Its
rate-limit folder is the shared one, so every crawl on this machine keeps one budget.
"""

import os
import subprocess
import sys
from pathlib import Path

from labels import Sample
from witnesses import DATA, OUT, REPO

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

CRAWL = OUT / "crawl"


class Audio:
    """Where a labelled recording's file is, and which tier it belongs to."""

    @staticmethod
    def path(row):
        if row["path"]:
            stored = Path(row["path"])
            relative = DATA / str(stored).split("/data/", 1)[-1]
            return next((p for p in (stored, relative) if p.is_file()), None)
        shelf = DATA / "species" / row["slug"] / "audio"
        return next((p for p in (shelf / f"{row['ref']}.mp3",
                                 *(CRAWL / "audio" / "xeno_canto").glob(f"{row['ref']}.*"))
                     if p.is_file() and p.suffix != ".part"), None)

    @staticmethod
    def tier(path):
        return "fetched" if CRAWL in path.parents else "on-disk"


class Fetcher:
    COMMAND = [str(REPO / "corvidcrawler" / ".venv" / "bin" / "corvidcrawler"), "crawl",
               "--source", "xeno_canto", "--max", "1", "--download", "--label", "0327"]

    def __init__(self):
        (CRAWL / "cache").mkdir(parents=True, exist_ok=True)
        shared = CRAWL / "cache" / "limits"
        if not shared.exists():
            shared.symlink_to(DATA / "cache" / "limits", target_is_directory=True)
        self.env = os.environ | {"DATA_DIR": str(CRAWL), "PROGRESS_DIR": str(CRAWL / "progress")}

    def fetch(self, ref):
        done = subprocess.run([*self.COMMAND, "--query", f"nr:{ref}"], env=self.env,
                              capture_output=True, text=True, timeout=900)
        return done.returncode == 0, (done.stdout + done.stderr).strip().splitlines()[-1:]


def main(limit=None):
    missing = [r for r in Sample("fresh").eligible() if Audio.path(r) is None][:limit]
    print(len(missing), "to fetch")
    fetcher, failed = Fetcher(), []
    run = Run("0327 fetching labelled recordings", ["fetch"])
    with run.stage("fetch") as stage:
        for i, row in enumerate(missing, 1):
            ok, last = fetcher.fetch(row["ref"])
            if not ok or Audio.path(row) is None:
                failed.append((row["ref"], *last))
                print(*failed[-1], flush=True)
                if len(failed) >= 5 and len(failed) == i:
                    raise SystemExit("the first five all failed, stopping")
            stage.update(i, len(missing), extra=f"{len(failed)} failed")
    print(len(missing) - len(failed), "fetched,", len(failed), "failed")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
