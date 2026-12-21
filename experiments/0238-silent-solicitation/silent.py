"""Screen the local video index for visible social interactions, without audio."""

import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0129-dense-video-index"))
sys.path.insert(0, str(HERE.parents[1] / "crowgpt/src"))
from corpus import DATA_DIR, Corpus
from crowgpt.progress import Run
from tracks import ClipIndex

OUT = DATA_DIR / "experiments" / HERE.name
PROMPTS = [
    [
        "a fledgling crow begging for food with its beak wide open and its wings fluttering",
        "a young crow crouching and flapping its wings next to an adult crow",
        "a baby crow opening its red mouth at its parent, begging to be fed",
        "a juvenile crow flapping both its wings while standing on the ground and facing a second crow",
    ],
    [
        "an adult crow feeding a young crow from its beak",
        "two black birds touching beaks",
        "a parent putting food into a begging fledgling's open beak",
        "two crows facing each other, feeding beak to beak",
    ],
    [
        "a pair of crows standing quietly next to each other",
        "two black birds standing side by side with wings folded",
        "an adult and a juvenile crow resting quietly on a branch",
        "two crows foraging on the ground",
    ],
    [
        "a crow flying with its wings open",
        "a crow alone in the sky",
        "a black bird landing on a branch",
        "a crow taking off into the air",
    ],
]


def vectorize():
    import torch
    from transformers import CLIPModel, CLIPTokenizer

    name = "openai/clip-vit-large-patch14"
    tokenizer = CLIPTokenizer.from_pretrained(name, local_files_only=True)
    model = CLIPModel.from_pretrained(name, local_files_only=True).eval()
    with torch.no_grad():
        ts = tokenizer(
            ["a photo of " + p + "." for prompts in PROMPTS for p in prompts],
            padding=True,
            return_tensors="pt",
        )
        out = model.get_text_features(**ts)
        v = getattr(out, "pooler_output", out)
        txt = (v / v.norm(dim=-1, keepdim=True)).numpy().astype("f").reshape(4, 4, -1)
    np.save(OUT / "text.npy", txt)


def hint(clip):
    path = Path(clip.video).parent / "post.json"
    if not path.is_file():
        return 0
    post = json.loads(path.read_text())
    s = " ".join(
        str(post.get(k, "") or "") for k in ["title", "caption", "selftext"]
    ).lower()
    # No acoustic adjectives or detectors. Hints serve for retrieval only.
    bird = re.search(
        r"\b(bab(?:y|ies)|young|fledg|fledl|offsp|juv|kid|chick|parent|nestling)", s
    )
    food = re.search(r"\b(fe[e]d|fed\b|food|hungr|give|mouth|beg(?:g|s|\b))", s)
    direct = re.search(
        r"\b(begging|wean|fledg|fledl|tantrum|wing fl|beak.to.beak|feeding (?:his|her|their|the) (?:baby|young))",
        s,
    )
    return int(bool(bird)) + int(bool(bird and food)) + 2 * int(bool(direct))


def assess(clip, txt):
    z = ClipIndex.of(clip.key)
    if (
        z is None
        or not z.readable
        or not len(z.scene_frame)
        or clip.duration_s < 4
        or not clip.audio
    ):
        return
    n = len(z.scene_frame)
    sec = z.scene_frame / z.fps
    frames = z.det_frame[z.crop_det]
    pos = np.searchsorted(z.scene_frame, frames)
    ok = (z.det_score[z.crop_det] > 0.40) & z.labelled(("bird",))[z.crop_det]
    box = z.det_box[z.crop_det]
    size = np.sqrt(np.prod(np.clip(box[:, 2:] - box[:, :2], 0, 1), axis=1))
    count = np.bincount(pos[ok & (size > 0.055)], minlength=n)
    width = np.zeros(n)
    np.maximum.at(width, pos[ok], size[ok])
    text = txt.mean(1)
    scene = z.scene_general @ text.T
    crop = z.crop_general @ text.T
    raw = np.zeros((n, 2))
    for k in (0, 1):

        def relative(x, k=k):
            return 100 * (x[:, k] - 0.65 * x[:, 2] - 0.35 * x[:, 3])

        best = np.full(n, -20.0)
        np.maximum.at(best, pos[ok], relative(crop)[ok])
        whole = relative(scene)
        raw[:, k] = 0.54 * whole + 0.46 * np.where(best <= -20, whole, best)
    hint_score = hint(clip)
    selection = (
        raw + 0.8 * np.minimum(count, 2)[:, None] + np.minimum(width * 4, 1)[:, None]
    )
    q = selection.max(axis=1)
    k = np.argmax(q)
    score = float(np.mean(np.sort(q)[-min(len(q), 3) :]))
    idx = np.argmax(selection, axis=0)
    return {
        "key": clip.key,
        "uploader": clip.uploader,
        "secs": clip.duration_s,
        "hint": hint_score,
        "score": score,
        "max": q[k],
        "at": sec[k],
        "both": int(sum(count >= 2)),
        "size": float(np.max(width)),
        "peaks": sec[idx].tolist(),
        "top": selection[idx, [0, 1]].tolist(),
        "available": int(sum(width > 0.05)),
    }


def signature(items):
    return hashlib.sha256("\n".join(x["key"] for x in items).encode()).hexdigest()


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    job = Run("0238 silent display search", ["prompts", "index"])
    with job.stage("prompts"):
        vectorize()
    with job.stage("index") as stage:
        txt = np.load(OUT / "text.npy")
        g = Corpus.load().clips
        data = []
        for i, clip in enumerate(g, 1):
            if item := assess(clip, txt):
                data.append(item)
            if i % 150 == 0 or i == len(g):
                stage.update(i, len(g))
    print(len(data), signature(data))
    (OUT / "ranking.json").write_text(
        json.dumps(data, allow_nan=False, default=lambda x: x.item())
    )


if __name__ == "__main__":
    main()
