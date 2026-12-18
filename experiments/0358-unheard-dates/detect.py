"""Average the original four detectors on each new full recording."""

from held import OUT, RAW, atomic, held, verify  # isort: skip

import numpy as np
import soundfile as sf
import torch
from crowgpt.progress import Run
from detector import Detector, infer, proposals
from stream import HOP, SECOND, SR, acoustic, levels_file
from stream import OUT as DEV


def load_models(folder=DEV / "models"):
    models = []
    for fold in range(4):
        net = Detector()
        net.load_state_dict(torch.load(folder / f"fold{fold}.pt", map_location="cpu", weights_only=True))
        models.append(net.eval())
    return models


def process(path, dest, models):
    info = sf.info(path)
    length = round(SECOND * info.frames / SR)
    frames = (info.frames + HOP - 1) // HOP
    bank = dest / "levels" / (path.stem + ".npy")
    post = dest / "posteriors" / bank.name
    cuts = dest / "proposals" / bank.name
    if not bank.is_file():
        atomic(bank, levels_file(path))
    x = acoustic(np.load(bank, allow_pickle=False))
    assert x.shape == (frames, 192)
    prob = np.mean([infer(m, x) for m in models], axis=0)
    assert prob.shape == (frames, 6) and np.isfinite(prob).all()
    np.testing.assert_allclose(prob[:, :4].sum(1), 1, atol=1e-5)
    atomic(post, prob)
    atomic(cuts, proposals(prob, length))
    return info.duration


def main():
    torch.set_num_threads(3)
    run = Run("0358 Continuous inference on unheard dates", ["verify", "apply"])
    with run.stage("verify") as stage:
        for done, total in verify():
            stage.update(done, total)
    with run.stage("apply") as stage:
        stems = held()
        for d in ("levels", "posteriors", "proposals"):
            (OUT / d).mkdir(exist_ok=True)
        models = load_models()
        length = 0
        for k, s in enumerate(stems):
            length += process(RAW / (s + ".flac"), OUT, models)
            stage.update(k + 1, len(stems))
        print(len(stems), "files", round(length / 3600, 3), "hours")


if __name__ == "__main__":
    main()
