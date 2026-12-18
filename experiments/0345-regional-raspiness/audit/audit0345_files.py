"""What each source file is: codec, sample rate, channels and bit rate, read with ffprobe."""

import json
import pickle
import sqlite3
import subprocess
from concurrent.futures import ThreadPoolExecutor

from audit0345_data import CACHES, DATA, AuditRows

CACHE = CACHES / "audit0345_files.pkl"
WORKERS = 16


class Probe:
    FIELDS = "format=bit_rate,duration:stream=codec_name,sample_rate,channels,bit_rate"

    def __call__(self, job):
        rid, path = job
        command = ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", self.FIELDS, "-of", "json", path]
        try:
            found = json.loads(subprocess.run(command, capture_output=True, timeout=60, check=True).stdout)
        except (subprocess.SubprocessError, ValueError):
            return rid, None
        stream = (found.get("streams") or [{}])[0]
        whole = found.get("format", {})
        return rid, {
            "codec": stream.get("codec_name"),
            "rate": int(stream.get("sample_rate") or 0),
            "channels": int(stream.get("channels") or 0),
            "kbps": float(stream.get("bit_rate") or whole.get("bit_rate") or 0) / 1000,
            "seconds": float(whole.get("duration") or 0),
        }


def file_facts():
    if CACHE.exists():
        return pickle.loads(CACHE.read_bytes())
    wanted = set(int(i) for i in AuditRows().ids)
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    jobs = [(i, p) for i, p in db.execute("select id, file_path from recordings where slug = 'american-crow'") if i in wanted]
    db.close()
    with ThreadPoolExecutor(WORKERS) as pool:
        found = dict(pool.map(Probe(), jobs))
    CACHES.mkdir(parents=True, exist_ok=True)
    CACHE.write_bytes(pickle.dumps(found))
    return found


if __name__ == "__main__":
    facts = file_facts()
    print(len(facts), "probed,", sum(v is None for v in facts.values()), "unreadable")
