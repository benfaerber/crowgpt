"""Learn concurrent voice and onset tracks. No group labels or social information."""

from scenes import CATEGORIES, METHODS, OUT, YEARS, Scenes, Tape, slots  # isort: skip

import hashlib
import json

import numpy as np
import torch
from crowgpt.progress import Run
from held import atomic
from rooks import load
from torch import nn
from torch.nn import functional as F
from twotimes import args, roster, splits

WIDTH = 112
STEPS = 2800
DILATIONS = (1, 2, 4, 8, 1, 2, 4)
POS = (5.0, 14.0)


class Block(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.body = nn.Sequential(
            nn.BatchNorm1d(WIDTH),
            nn.SiLU(),
            nn.Conv1d(WIDTH, WIDTH, 3, dilation=d, padding=d, bias=False),
            nn.BatchNorm1d(WIDTH),
            nn.SiLU(),
            nn.Dropout1d(0.1),
            nn.Conv1d(WIDTH, WIDTH, 1, bias=False),
        )

    def forward(self, x):
        return x + self.body(x)


def network():
    return nn.Sequential(
        nn.Conv1d(192, WIDTH, 1, bias=False),
        *(Block(k) for k in DILATIONS),
        nn.BatchNorm1d(WIDTH),
        nn.SiLU(),
        nn.Conv1d(WIDTH, CATEGORIES * 2, 1),
    )


def fit(scenes, natural, seed, update, steps=STEPS):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = network().train()
    opt = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=0.015)
    schedule = torch.optim.lr_scheduler.OneCycleLR(opt, 0.003, steps, pct_start=0.08)
    weight = torch.tensor(POS).repeat_interleave(CATEGORIES)
    average = 0.0
    for i in range(1, steps + 1):
        x, y, ok = map(torch.from_numpy, scenes.draw(rng, natural))
        opt.zero_grad(set_to_none=True)
        z = model(x.transpose(1, 2).contiguous()).transpose(1, 2)
        ce = F.binary_cross_entropy_with_logits(z, y, pos_weight=weight, reduction="none")
        val = (ce * ok.unsqueeze(2)).sum() / (ok.sum() * CATEGORIES)
        if not torch.isfinite(val):
            raise ValueError("Nonfinite loss")
        val.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        opt.step()
        schedule.step()
        average += val.item()
        if not i % 20:
            update(i, average / 20)
            average = 0.0
    return model.eval()


@torch.inference_mode()
def infer(model, x, indices, chunk=4096):
    radius = sum(DILATIONS)
    columns = CATEGORIES + np.array(indices)
    result = []
    for i in range(0, len(x), chunk):
        a, b = max(0, i - radius), min(i + chunk + radius, len(x))
        logits = model(torch.from_numpy(x[a:b].T.copy())[None, :])[0].T
        starts = torch.sigmoid(logits[:, columns] - np.log(POS[1]))
        result.append(starts[i - a : i + chunk - a].numpy().copy())
    track = np.concatenate(result)
    assert len(track) == len(x) and np.isfinite(track).all()
    return track


def fingerprint(stems, names, method, seed):
    from scenes import HERE

    content = (HERE / "scenes.py").read_bytes() + (HERE / "voice_tracks.py").read_bytes()
    raw = json.dumps([sorted(stems), names, method, seed], sort_keys=True).encode()
    return hashlib.sha256(content + raw).hexdigest()


def train(batch, training, names, method, fold, update):
    tag = OUT / "models" / f"{method}-{fold}.pt"
    seed = 3850 + fold
    expected = fingerprint(training.keys(), names, method, seed)
    if tag.exists():
        state = torch.load(tag, map_location="cpu", weights_only=True)
        if state["signature"] != expected:
            raise ValueError("Unexpected training manifest or model source")
        net = network()
        net.load_state_dict(state["weights"])
        update(STEPS, 0)
        return net.eval()
    if not batch.dev:
        raise ValueError("Complete the development fits first")
    bank = Scenes(list(training.values()))
    net = fit(bank, method == "natural", seed, update)
    tmp = tag.with_suffix(".partial")
    torch.save({"signature": expected, "weights": net.state_dict()}, tmp)
    tmp.replace(tag)
    return net


def main():
    torch.set_num_threads(4)
    batch = args()
    files, groups = load()
    names = {y: groups[y].names for y in YEARS}
    key = slots(names)
    assert len(key) == CATEGORIES
    run = Run("0385 Direct voice tracks " + batch.dest.name, ["prepare", "fit", "predict"])
    with run.stage("prepare") as stage:
        (OUT / "models").mkdir(parents=True, exist_ok=True)
        all_train = roster()
        tapes = {}
        for i, s in enumerate(all_train):
            tapes[s] = Tape.load(s, files[int(s[:4])][s], key) if batch.dev else None
            stage.update(i + 1, len(all_train))
        if batch.dev:
            print("isolated calls", sum(len(t.voices) for t in tapes.values()), flush=True)
        for method in METHODS:
            (OUT / batch.dest.name / method).mkdir(parents=True, exist_ok=True)
    models = {}
    with run.stage("fit") as stage:
        for fold, stems, test in splits(batch):
            for method in METHODS:
                trained = {s: tapes[s] for s in stems}

                count = len(models)

                def update(i, loss, done=count, name=method, k=fold):
                    stage.update(done * STEPS + i, 8 * STEPS, f"{name} {k + 1}/4  loss {loss:.4f}")

                models[method, fold] = train(batch, trained, names, method, fold, update)
                print(method, fold, "training dates", len({s[:8] for s in stems}), flush=True)
    del tapes
    with run.stage("predict") as stage:
        for i, s in enumerate(batch.stems):
            y = int(s[:4])
            indices = [key[y, name] for name in names[y]]
            x = batch.frames(s)
            folds = [fold for fold, _, test in splits(batch) if s in test]
            assert len(folds) == (1 if batch.dev else 4)
            for method in METHODS:
                track = np.mean([infer(models[method, k], x, indices) for k in folds], axis=0)
                atomic(OUT / batch.dest.name / method / (s + ".npy"), track)
            stage.update(i + 1, len(batch.stems))


if __name__ == "__main__":
    main()
