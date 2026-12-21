"""Find audio-timed tracks in 0129 and decode local muted crops for 0132."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent / "0129-dense-video-index"), str(ROOT / "crowgpt/src")]
from corpus import Corpus, DATA_DIR
from crowgpt.progress import Run
from prompts import PromptBank, WHICH_ANIMAL
from tracks import ClipIndex, Tracker, BirdsInView

OUT = DATA_DIR / "experiments" / HERE.name
AUDIO = DATA_DIR / "experiments/0126-video-summon-call"
FPS, SIDE = 25, 224


def read(path):
    return json.loads(path.read_text())


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def calls(row):
    for c in row["caws"]:
        a, b = c["onset"], c["offset"]
        if .1 <= b - a <= .6 and any(
            w["start_s"] + .06 <= a and b <= w["end_s"] - .06 and w["p_several"] < .583
            for w in row["windows"]
        ):
            yield a, b


def eligible(index, track, tax, f):
    if f not in track.frames:
        return None
    i = track.frames.index(f)
    if track.frames[max(0, i-4):i+5] != list(range(f-4, f+5)):
        return None
    p = [tax[d] for d in track.detections if d in tax]
    if not p or np.mean(p) < .5:
        return None
    x, y, u, z = np.array(track.boxes[i-4:i+5]).T
    size = float(np.median(track.sizes()[i-4:i+5]))
    if size < .08 or min(x.min(), y.min(), 1-u.max(), 1-z.max()) <= .005:
        return None
    return dict(size=size, det=int(track.detections[i]), boxes=index.det_box[track.detections[i-4:i+5]].tolist())


def inventory(row):
    clip = clips[row["key"]]
    return candidates_at(clip, list(calls(row)))


def candidates_at(clip, times):
    """The time list may also be supplied by a reviewer or another segmenter."""
    if not times:
        return []
    s = ClipIndex.of(clip.key)
    if s is None or not s.readable or not s.crop_det.size:
        return []
    assert s.fps == 5
    tracks = Tracker(.6, 3).tracks(s)
    counts = BirdsInView(s, tracks).per_frame
    tax = dict(zip(s.crop_det, bank.answer(WHICH_ANIMAL, s.crop_taxonomic)[:, 0]))
    events = []
    for a, b in times:
        mid = (a+b)/2
        f = int(mid*s.fps)
        if f < 4 or f+4 >= s.frames or counts[f] not in (1, 2) or np.any(counts[f-4:f+5] != counts[f]):
            continue
        birds = [v for t in tracks if (v := eligible(s, t, tax, f))]
        if len(birds) != counts[f]:
            continue
        token = hashlib.sha256(f"0132/{clip.key}/{a}/{b}".encode()).hexdigest()
        if int(token[-1], 16) % 2:
            birds.reverse()
        events.append(dict(id=token[:12], key=clip.key, up=clip.uploader, start=a, end=b,
                           width=s.meta["width"], height=s.meta["height"], birds=birds))
    return events


def rectangle(box, width, height):
    x, y, u, z = box
    side = max(8, round(1.32 * max((u-x)*width, (z-y)*height)))
    cx, cy = (x+u)*width/2, (y+z)*height/2
    return round(cx-side/2), round(cy-side/2), side


def decode_frames(event):
    w, h = event["width"], event["height"]
    # Fixed rectangles throughout. Following the box every frame would turn
    # detector jitter into artificial pixel motion and normalize away expansion.
    mid = (event["start"] + event["end"]) / 2
    begin = mid - .82
    if begin < 0:
        return "short lead"
    command = ["ffmpeg", "-v", "error", "-threads", "1", "-ss", str(begin),
               "-i", videos[event["key"]].video, "-an", "-filter_threads", "1",
               "-vf", f"fps={FPS},scale={w}:{h}", "-frames:v", "41",
               "-pix_fmt", "gray", "-f", "rawvideo", "-"]
    result = subprocess.run(command, capture_output=True, timeout=90)
    if result.returncode or len(result.stdout) != 41*w*h:
        return "decode or short tail"
    return np.frombuffer(result.stdout, np.uint8).reshape(41, h, w)


def crop_track(frames, box):
    x, y, length = rectangle(box, frames.shape[2], frames.shape[1])
    crop = (x, y, x+length, y+length)
    return np.stack([np.asarray(Image.fromarray(im).crop(crop).resize(
        (SIDE, SIDE), Image.Resampling.BILINEAR)) for im in frames])


def decode(event):
    path = OUT / "crops" / (event["id"] + ".npz")
    if path.exists():
        return
    frames = decode_frames(event)
    if isinstance(frames, str):
        return frames
    stacks = [crop_track(frames, b["boxes"][4]) for b in event["birds"]]
    temp = path.with_suffix(".tmp")
    with temp.open("wb") as out:
        np.savez(out, pixels=np.stack(stacks))
    temp.replace(path)


def setup(need_audio=False):
    global bank, videos, clips
    bank = PromptBank()
    corpus = Corpus.load()
    videos = corpus.by_key
    if not need_audio:
        return
    clips = {r["key"]: corpus.by_video[r["video"]] for r in read(AUDIO/"manifest.json")
             if r["video"] in corpus.by_video}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    (OUT/"crops").mkdir(parents=True, exist_ok=True)
    run = Run("0132 caller ID", ["match", "decode"])
    with ProcessPoolExecutor(args.jobs, initializer=setup, initargs=(True,)) as pool:
        with run.stage("match") as stage:
            audio = read(AUDIO/"audio_records.json")
            rows = []
            for i, events in enumerate(pool.map(inventory, audio), 1):
                rows.extend(events)
                if i % 25 == 0:
                    stage.update(i, total=len(audio))
            rows.sort(key=lambda e: (-len(e["birds"]), e["id"]))
            assert len(set(e["id"] for e in rows)) == len(rows)
            dump(OUT/"events.json", rows)
            print(Counter(len(e["birds"]) for e in rows), flush=True)
        with run.stage("decode") as stage:
            failed = {}
            for i, (event, error) in enumerate(zip(rows, pool.map(decode, rows)), 1):
                if error:
                    failed[event["id"]] = error
                if i % 10 == 0 or i == len(rows):
                    stage.update(i, total=len(rows), extra=f"{len(failed)} skipped")
            dump(OUT/"failed.json", failed)
            print(Counter(failed.values()))


if __name__ == "__main__":
    main()
