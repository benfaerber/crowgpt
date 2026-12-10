"""The GPU pass: look at every clip once and write down what was in the frames.

For each clip, at 5 frames a second: every detection, and how far the camera
moved since the frame before. Once a second: an embedding of the whole frame
and of each detected animal, from a general model and a taxonomic one. Nothing
here decides what a detection means; `tracks.py` and the readers after it do,
from the file this writes, without opening the video again.

    data/venvs/video-index/bin/python experiments/0129-dense-video-index/index.py
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, IterableDataset, get_worker_info
from torchvision.ops import roi_align

from corpus import OUT_DIR, REPO, Clip, Corpus

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

warnings.filterwarnings("ignore")

FPS = 5
EMBED_EVERY = FPS
MAX_SIDE = 960
MAX_SECONDS = 1200
CHUNK = 16
MIN_SCORE = 0.25
MAX_DETECTIONS = 20
MAX_CROPS = 8
CROP_MARGIN = 1.2
EMBED_SIDE = 224
CLIP_MEAN = (0.48145466, 0.4578275, 0.40821073)
CLIP_STD = (0.26862954, 0.26130258, 0.27577711)
DEVICE = "cuda"
REPORT_EVERY_S = 20


class CameraMotion:
    """How far the picture moved between two frames, by phase correlation on
    a thumbnail. A pan shows as a shift with a sharp peak; a cut shows as no
    peak at all."""

    WIDTH = 128

    def __init__(self):
        self.previous = None

    def measure(self, frame: np.ndarray) -> tuple[float, float, float, float]:
        step = max(1, frame.shape[1] // self.WIDTH)
        gray = frame[::step, ::step].astype(np.float32).mean(axis=2) / 255.0
        previous, self.previous = self.previous, gray
        if previous is None:
            return 0.0, 0.0, 1.0, 0.0
        cross = np.fft.rfft2(gray - gray.mean()) * np.conj(np.fft.rfft2(previous - previous.mean()))
        surface = np.fft.irfft2(cross / np.maximum(np.abs(cross), 1e-8), s=gray.shape)
        y, x = np.unravel_index(np.argmax(surface), surface.shape)
        height, width = gray.shape
        dy = y - height if y > height // 2 else y
        dx = x - width if x > width // 2 else x
        return dx / width, dy / height, float(surface[y, x]), float(np.abs(gray - previous).mean())


class FrameReader:
    """A clip's frames at a fixed rate, upright, longest side capped."""

    def __init__(self, clip: Clip):
        self.clip = clip
        self.width, self.height = self._size()

    def chunks(self):
        command = ["ffmpeg", "-v", "error", "-i", self.clip.video, "-t", str(MAX_SECONDS), "-an",
                   "-vf", f"fps={FPS},scale={self.width}:{self.height}",
                   "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
        size = self.width * self.height * 3
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
            while True:
                raw = process.stdout.read(size * CHUNK)
                count = len(raw) // size
                if count == 0:
                    return
                yield np.frombuffer(raw[:count * size], dtype=np.uint8).reshape(count, self.height, self.width, 3)

    def _size(self) -> tuple[int, int]:
        probe = json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", self.clip.video],
            stderr=subprocess.DEVNULL))["streams"][0]
        width, height = probe["width"], probe["height"]
        turns = [side.get("rotation") for side in probe.get("side_data_list", [])]
        turns.append(probe.get("tags", {}).get("rotate"))
        if any(turn is not None and abs(int(float(turn))) % 180 == 90 for turn in turns):
            width, height = height, width
        scale = min(1.0, MAX_SIDE / max(width, height))
        return max(2, int(width * scale) // 2 * 2), max(2, int(height * scale) // 2 * 2)


class ClipFrames(IterableDataset):
    """Chunks of frames from many clips at once, one clip per worker at a
    time, so a twenty-minute clip does not hold up the short ones."""

    def __init__(self, clips: list[Clip]):
        self.clips = clips

    def __iter__(self):
        worker = get_worker_info()
        mine = range(len(self.clips)) if worker is None else range(worker.id, len(self.clips), worker.num_workers)
        for number in mine:
            yield from self._one(number)

    def _one(self, number: int):
        try:
            reader = FrameReader(self.clips[number])
            motion = CameraMotion()
            start, held = 0, None
            for frames in reader.chunks():
                if held is not None:
                    yield held
                held = {"clip": number, "start": start, "last": False, "error": "",
                        "frames": torch.from_numpy(frames.copy()),
                        "motion": np.array([motion.measure(frame) for frame in frames], dtype=np.float32)}
                start += len(frames)
            if held is None:
                raise ValueError("no frames decoded")
            held["last"] = True
            yield held
        except Exception as error:
            yield {"clip": number, "start": 0, "last": True, "error": f"{type(error).__name__}: {error}"[:200],
                   "frames": torch.zeros((0, 2, 2, 3), dtype=torch.uint8), "motion": np.zeros((0, 4), np.float32)}


@dataclass
class Detections:
    boxes: torch.Tensor
    scores: torch.Tensor
    labels: torch.Tensor

    def best(self, limit: int) -> "Detections":
        order = self.scores.argsort(descending=True)[:limit]
        return Detections(self.boxes[order].clamp(0, 1), self.scores[order], self.labels[order])


class Detector:
    """Frames in as a float batch in 0..1; boxes out as fractions of the frame."""

    NAME = ""
    SIDE = 640
    classes: list[str]
    #: What is worth a crop. COCO has no flying-bird class of its own and
    #: calls a distant one a kite or an aeroplane often enough to keep both.
    ANIMALS: tuple[str, ...] = ()

    def animal_labels(self) -> torch.Tensor:
        return torch.tensor([self.classes.index(name) for name in self.ANIMALS], device=DEVICE)

    def detect(self, frames: torch.Tensor) -> list[Detections]:
        raise NotImplementedError

    def _square(self, frames: torch.Tensor) -> torch.Tensor:
        return F.interpolate(frames, size=(self.SIDE, self.SIDE), mode="bilinear", antialias=True)

    @staticmethod
    def named(name: str) -> "Detector":
        return {kind.NAME: kind for kind in (CocoDetector, OpenVocabularyDetector)}[name]()


class CocoDetector(Detector):
    """RT-DETRv2: eighty fixed classes, of which `bird` is the one that matters."""

    NAME = "rtdetr"
    CHECKPOINT = "PekingU/rtdetr_v2_r50vd"
    ANIMALS = ("bird", "kite", "aeroplane", "cat", "dog")

    def __init__(self):
        from transformers import AutoImageProcessor, RTDetrV2ForObjectDetection

        self.processor = AutoImageProcessor.from_pretrained(self.CHECKPOINT)
        self.model = RTDetrV2ForObjectDetection.from_pretrained(self.CHECKPOINT).to(DEVICE).half().eval()
        labels = self.model.config.id2label
        self.classes = [labels[i] for i in range(len(labels))]

    @torch.no_grad()
    def detect(self, frames):
        outputs = self.model(pixel_values=self._square(frames).half())
        unit = torch.ones((len(frames), 2), device=DEVICE)
        found = self.processor.post_process_object_detection(outputs, target_sizes=unit, threshold=MIN_SCORE)
        return [Detections(f["boxes"].float(), f["scores"].float(), f["labels"]) for f in found]


class OpenVocabularyDetector(Detector):
    """OmDet-Turbo, asked for the animals by name."""

    NAME = "omdet"
    CHECKPOINT = "omlab/omdet-turbo-swin-tiny-hf"
    MEAN = (123.675, 116.28, 103.53)
    STD = (58.395, 57.12, 57.375)
    ANIMALS = ("bird", "crow", "hawk", "owl", "eagle", "dog", "cat", "squirrel")

    def __init__(self):
        from transformers import AutoProcessor, OmDetTurboForObjectDetection

        self.classes = ["bird", "crow", "hawk", "owl", "eagle", "person", "dog", "cat", "squirrel"]
        self.processor = AutoProcessor.from_pretrained(self.CHECKPOINT)
        self.model = OmDetTurboForObjectDetection.from_pretrained(self.CHECKPOINT).to(DEVICE).eval()
        self.mean = torch.tensor(self.MEAN, device=DEVICE).view(1, 3, 1, 1)
        self.std = torch.tensor(self.STD, device=DEVICE).view(1, 3, 1, 1)
        self.prompts = {}

    @torch.no_grad()
    def detect(self, frames):
        count = len(frames)
        pixels = (self._square(frames) * 255 - self.mean) / self.std
        with torch.autocast("cuda", dtype=torch.float16):
            outputs = self.model(pixel_values=pixels, **self._prompt(count))
        found = self.processor.post_process_grounded_object_detection(
            outputs, text_labels=[self.classes] * count, threshold=MIN_SCORE, target_sizes=[(1, 1)] * count)
        return [Detections(f["boxes"].float().to(DEVICE), f["scores"].float().to(DEVICE),
                           torch.tensor([self.classes.index(name) for name in f["text_labels"]],
                                        dtype=torch.long, device=DEVICE))
                for f in found]

    def _prompt(self, count: int) -> dict:
        if count not in self.prompts:
            from PIL import Image

            blank = Image.new("RGB", (self.SIDE, self.SIDE))
            encoded = self.processor(images=[blank] * count, text=[self.classes] * count, return_tensors="pt")
            self.prompts[count] = {name: value.to(DEVICE) for name, value in encoded.items() if name != "pixel_values"}
        return self.prompts[count]


class Embedders:
    """Two views of the same picture. CLIP knows scenes and postures; BioCLIP 2
    knows which animal. Both take the same 224-pixel input and normalisation."""

    CLIP = "openai/clip-vit-large-patch14"
    BIOCLIP = "hf-hub:imageomics/bioclip-2"

    def __init__(self):
        import open_clip
        from transformers import CLIPModel

        self.clip = CLIPModel.from_pretrained(self.CLIP).to(DEVICE).half().eval()
        self.bioclip = open_clip.create_model_and_transforms(self.BIOCLIP)[0].to(DEVICE).half().eval()
        self.mean = torch.tensor(CLIP_MEAN, device=DEVICE).view(1, 3, 1, 1)
        self.std = torch.tensor(CLIP_STD, device=DEVICE).view(1, 3, 1, 1)

    @torch.no_grad()
    def general(self, pictures: torch.Tensor) -> np.ndarray:
        features = self.clip.get_image_features(pixel_values=self._ready(pictures))
        features = getattr(features, "pooler_output", features)
        return self._unit(features)

    @torch.no_grad()
    def taxonomic(self, pictures: torch.Tensor) -> np.ndarray:
        return self._unit(self.bioclip.encode_image(self._ready(pictures)))

    def _ready(self, pictures):
        return ((pictures - self.mean) / self.std).half()

    @staticmethod
    def _unit(features):
        features = features.float()
        return (features / features.norm(dim=-1, keepdim=True)).cpu().numpy().astype(np.float16)


class Views:
    """The 224-pixel pictures the embedders are shown."""

    @staticmethod
    def whole(frames: torch.Tensor) -> torch.Tensor:
        """The frame padded to a square, so a wide shot keeps its edges."""
        height, width = frames.shape[-2:]
        side = max(height, width)
        left, top = (side - width) // 2, (side - height) // 2
        padded = F.pad(frames, (left, side - width - left, top, side - height - top))
        return F.interpolate(padded, size=(EMBED_SIDE, EMBED_SIDE), mode="bilinear", antialias=True)

    @staticmethod
    def crops(frames: torch.Tensor, frame_of: torch.Tensor, boxes: torch.Tensor) -> torch.Tensor:
        """A square around each box with a margin; beyond the frame is black."""
        height, width = frames.shape[-2:]
        scale = torch.tensor([width, height, width, height], device=boxes.device)
        pixels = boxes * scale
        centre = (pixels[:, :2] + pixels[:, 2:]) / 2
        half = (pixels[:, 2:] - pixels[:, :2]).max(dim=1).values.clamp(min=8) * CROP_MARGIN / 2
        squares = torch.cat([centre - half[:, None], centre + half[:, None]], dim=1)
        rois = torch.cat([frame_of[:, None].float(), squares], dim=1)
        return roi_align(frames, rois, output_size=EMBED_SIDE, sampling_ratio=4, aligned=True)


class ClipRecord:
    """Everything seen in one clip, gathered chunk by chunk and written once."""

    def __init__(self, clip: Clip):
        self.clip = clip
        self.size = (0, 0)
        self.motion, self.boxes, self.scores, self.labels, self.frames = [], [], [], [], []
        self.crop_detection, self.crop_general, self.crop_taxonomic = [], [], []
        self.scene_frame, self.scene_general = [], []
        self.detections = 0

    def add_detections(self, frame: int, found: Detections):
        self.boxes.append(found.boxes.cpu().numpy().astype(np.float16))
        self.scores.append(found.scores.cpu().numpy().astype(np.float16))
        self.labels.append(found.labels.cpu().numpy().astype(np.int16))
        self.frames.append(np.full(len(found.scores), frame, dtype=np.int32))
        first = self.detections
        self.detections += len(found.scores)
        return first

    def save(self, folder: Path, detector: Detector, error: str = ""):
        def stack(parts, shape, kind):
            return np.concatenate(parts) if parts else np.zeros(shape, dtype=kind)

        meta = {"key": self.clip.key, "fps": FPS, "embed_every": EMBED_EVERY, "width": self.size[0],
                "height": self.size[1], "detector": detector.NAME, "classes": detector.classes, "error": error}
        np.savez_compressed(
            folder / f"{self.clip.key}.npz",
            meta=json.dumps(meta),
            motion=stack(self.motion, (0, 4), np.float32),
            det_frame=stack(self.frames, (0,), np.int32),
            det_box=stack(self.boxes, (0, 4), np.float16),
            det_score=stack(self.scores, (0,), np.float16),
            det_label=stack(self.labels, (0,), np.int16),
            crop_det=np.array(self.crop_detection, dtype=np.int32),
            crop_general=stack(self.crop_general, (0, 768), np.float16),
            crop_taxonomic=stack(self.crop_taxonomic, (0, 768), np.float16),
            scene_frame=np.array(self.scene_frame, dtype=np.int32),
            scene_general=stack(self.scene_general, (0, 768), np.float16),
        )


class Indexer:
    def __init__(self, detector: Detector, embedders: Embedders | None, folder: Path):
        self.detector = detector
        self.embedders = embedders
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)

    def run(self, clips: list[Clip], workers: int):
        todo = [clip for clip in clips if not (self.folder / f"{clip.key}.npz").exists()]
        todo.sort(key=lambda clip: -clip.duration_s)
        total = sum(int(min(clip.duration_s, MAX_SECONDS) * FPS) for clip in todo)
        run = Run(f"0129 — dense video index ({self.detector.NAME})", stages=["index"])
        loader = DataLoader(ClipFrames(todo), batch_size=None, num_workers=workers, prefetch_factor=2)
        open_records, frames_done, clips_done, failed, reported = {}, 0, 0, 0, time.monotonic()
        with run.stage("index") as stage:
            stage.update(0, total=total, extra=f"{len(todo)} clips to do, {len(clips) - len(todo)} already indexed")
            for chunk in loader:
                record = open_records.setdefault(chunk["clip"], ClipRecord(todo[chunk["clip"]]))
                if len(chunk["frames"]):
                    self._see(record, chunk)
                    frames_done += len(chunk["frames"])
                if chunk["last"]:
                    record.save(self.folder, self.detector, chunk["error"])
                    del open_records[chunk["clip"]]
                    clips_done += 1
                    failed += bool(chunk["error"])
                if time.monotonic() - reported > REPORT_EVERY_S or chunk["last"] and clips_done == len(todo):
                    reported = time.monotonic()
                    stage.update(min(frames_done, total), total=total,
                                 extra=f"{clips_done}/{len(todo)} clips, {failed} unreadable")
        run.note(f"Indexed {clips_done} clips ({failed} unreadable), {frames_done} frames")

    def _see(self, record: ClipRecord, chunk: dict):
        frames = chunk["frames"].to(DEVICE).permute(0, 3, 1, 2).float() / 255.0
        record.size = (frames.shape[-1], frames.shape[-2])
        record.motion.append(chunk["motion"])
        found = [each.best(MAX_DETECTIONS) for each in self.detector.detect(frames)]
        firsts = [record.add_detections(chunk["start"] + offset, each) for offset, each in enumerate(found)]
        if self.embedders is None:
            return
        offsets = [o for o in range(len(found)) if (chunk["start"] + o) % EMBED_EVERY == 0]
        if not offsets:
            return
        record.scene_frame.extend(chunk["start"] + o for o in offsets)
        record.scene_general.append(self.embedders.general(Views.whole(frames[offsets])))
        wanted = self.detector.animal_labels()
        frame_of, boxes = [], []
        for o in offsets:
            animals = torch.isin(found[o].labels, wanted).nonzero().flatten()[:MAX_CROPS]
            frame_of.append(torch.full((len(animals),), o, device=DEVICE))
            boxes.append(found[o].boxes[animals])
            record.crop_detection.extend(firsts[o] + int(a) for a in animals)
        boxes = torch.cat(boxes)
        if len(boxes):
            crops = Views.crops(frames, torch.cat(frame_of), boxes)
            record.crop_general.append(self.embedders.general(crops))
            record.crop_taxonomic.append(self.embedders.taxonomic(crops))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--detector", default=CocoDetector.NAME, choices=[CocoDetector.NAME, OpenVocabularyDetector.NAME])
    parser.add_argument("--keys", type=Path, help="a JSON list of clip keys; the whole corpus when absent")
    parser.add_argument("--out", default="index")
    parser.add_argument("--no-embeddings", action="store_true")
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()

    corpus = Corpus.load()
    clips = [corpus.by_key[key] for key in json.loads(args.keys.read_text())] if args.keys else corpus.clips
    embedders = None if args.no_embeddings else Embedders()
    Indexer(Detector.named(args.detector), embedders, OUT_DIR / args.out).run(clips, args.workers)


if __name__ == "__main__":
    main()
