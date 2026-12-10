"""The clips the index covers: every video under the folders it is pointed at.

Two layouts are understood. A folder of per-clip folders, each holding
`video.mp4` beside `audio.mp4` and a `post.json`; and a folder of bare video
files whose parent carries a `clips.jsonl` naming each one's audio and
channel. Keys and uploaders are hashed, as in the experiments before this one.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0129-dense-video-index"
VIDEO_SUFFIXES = (".mp4", ".webm", ".mkv", ".mov")
UPLOADER_FIELDS = ("author", "ownerUsername", "username", "channel_id", "channel")


def opaque(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]


@dataclass(frozen=True)
class Clip:
    key: str
    uploader: str
    video: str
    audio: str | None
    duration_s: float

    @property
    def held_out(self) -> bool:
        """Half the uploaders are set aside: nothing is tuned on their clips."""
        return int(self.uploader, 16) % 2 == 1


class ClipFolder:
    """One source folder, in whichever of the two layouts it uses."""

    def __init__(self, path: Path):
        self.path = path.resolve()
        self.name = f"{self.path.parent.name}/{self.path.name}"

    def clips(self):
        listed = self._listing()
        for entry in sorted(self.path.iterdir()):
            if entry.is_dir() and (entry / "video.mp4").exists():
                audio = entry / "audio.mp4"
                yield self._clip(entry.name, entry / "video.mp4", audio if audio.exists() else None,
                                 self._post_uploader(entry / "post.json"))
            elif entry.suffix in VIDEO_SUFFIXES:
                row = listed.get(entry.stem, {})
                yield self._clip(entry.stem, entry, row.get("audio"), row.get("channel_id"))

    def _clip(self, name, video, audio, uploader):
        identity = f"{self.name}/{name}"
        return {
            "key": opaque(f"0129:{identity}"),
            "uploader": opaque(f"up:{(uploader or identity).strip().lower()}"),
            "video": str(video),
            "audio": str(audio) if audio else None,
        }

    def _listing(self) -> dict:
        listing = self.path.parent / "clips.jsonl"
        if not listing.exists():
            return {}
        rows = [json.loads(line) for line in listing.read_text().splitlines() if line.strip()]
        return {row["id"]: row for row in rows}

    @staticmethod
    def _post_uploader(post: Path) -> str | None:
        if not post.exists():
            return None
        try:
            fields = json.loads(post.read_text())
        except ValueError:
            return None
        for field in UPLOADER_FIELDS:
            value = fields.get(field)
            if isinstance(value, str) and value.strip().lower() not in ("", "[deleted]", "none"):
                return value
        return None


class Corpus:
    MANIFEST = OUT_DIR / "manifest.json"

    def __init__(self, clips: list[Clip]):
        self.clips = clips
        self.by_key = {clip.key: clip for clip in clips}
        self.by_video = {clip.video: clip for clip in clips}

    @classmethod
    def discover(cls, folders: list[Path]) -> "Corpus":
        found = [row for folder in folders for row in ClipFolder(folder).clips()]
        with ThreadPoolExecutor(24) as pool:
            durations = list(pool.map(lambda row: cls._duration(row["video"]), found))
        clips = [Clip(duration_s=d, **row) for row, d in zip(found, durations) if d > 0]
        return cls(sorted(clips, key=lambda clip: clip.key))

    @classmethod
    def load(cls) -> "Corpus":
        return cls([Clip(**row) for row in json.loads(cls.MANIFEST.read_text())])

    def save(self):
        self.MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        self.MANIFEST.write_text(json.dumps([asdict(clip) for clip in self.clips], indent=1) + "\n")

    @property
    def hours(self) -> float:
        return sum(clip.duration_s for clip in self.clips) / 3600

    @staticmethod
    def _duration(video: str) -> float:
        try:
            out = subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                stderr=subprocess.DEVNULL)
            return round(float(out), 2)
        except (subprocess.CalledProcessError, ValueError):
            return 0.0


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="List every clip under the given folders.")
    parser.add_argument("--source-dirs", nargs="+", required=True, type=Path)
    corpus = Corpus.discover(parser.parse_args().source_dirs)
    corpus.save()
    held = sum(clip.held_out for clip in corpus.clips)
    print(f"{len(corpus.clips)} clips, {corpus.hours:.1f} h, {held} held out -> {Corpus.MANIFEST}")
