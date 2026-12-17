"""Score every stored three-second window: crow, other species, begging, rattle, company."""

from __future__ import annotations

import os
import pickle
import sys
from importlib import util
from pathlib import Path

import joblib
import numpy as np

from catalog import DATA, OUT, REPO, load

BANK = DATA / "experiments" / "0229-archive-voices"
COUNT_HEAD = DATA / "experiments" / "0109-crow-count" / "count_head.joblib"
BANK_RATE = 48000
CORVIDS = ("corvus ", "coloeus ", "pica ", "cyanocitta ", "nucifraga ", "aphelocoma ", "perisoreus ")


def module(name: str, path: Path):
    spec = util.spec_from_file_location(name, path)
    loaded = util.module_from_spec(spec)
    sys.modules[name] = loaded
    spec.loader.exec_module(loaded)
    return loaded


class SpeciesLayer:
    """BirdNET's last layer alone, so stored embeddings give species scores with no place or week filter."""

    def __init__(self):
        import birdnetlib
        import tflite_runtime.interpreter as tflite

        root = Path(birdnetlib.__file__).parent
        net = tflite.Interpreter(model_path=str(next(root.rglob("*Model_FP32.tflite"))), num_threads=1)
        net.allocate_tensors()
        details = net.get_tensor_details()
        self.weight = net.get_tensor(next(d["index"] for d in details if list(d["shape"]) == [6522, 1024]))
        self.bias = net.get_tensor(next(d["index"] for d in details
                                        if list(d["shape"]) == [6522] and "BiasAdd" in d["name"]))
        labels = next(root.rglob("*Labels.txt")).read_text().splitlines()
        names = [line.lower() for line in labels]
        self.crow = next(i for i, n in enumerate(names) if n.startswith("corvus brachyrhynchos"))
        self.corvid = np.array([n.startswith(CORVIDS[:3]) for n in names])
        raptors = module("exp102", REPO / "experiments" / "0102-archive-remarks-semantics" / "run.py").RAPTOR_TERMS
        self.raptor = np.array([any(t in n for t in raptors) for n in names])
        self.labels = labels

    def probabilities(self, embeddings: np.ndarray) -> np.ndarray:
        logits = embeddings @ self.weight.T + self.bias
        return 1 / (1 + np.exp(-np.clip(logits, -15, 15)))


class Heads:
    """The project's frozen begging, rattle and company scores."""

    def __init__(self):
        firing = module("exp111", REPO / "experiments" / "0111-how-often-does-the-begging-head-cry-wolf" / "run.py")
        begging = firing.FrozenBeggingHead()
        self.begging, self.begging_cut = begging.score, begging.threshold
        self.begging_training = begging.training_files
        rattle = module("rattle", REPO / "experiments" / "0213-rattle-transfer" / "rattle.py")
        self.rattle = rattle.head()[0].decision_function
        count = joblib.load(COUNT_HEAD)
        self.company = lambda x: count.predict_proba(x)[:, 1]


class WindowScorer:
    def __init__(self):
        self.species, self.heads = SpeciesLayer(), Heads()

    def score(self, item: dict) -> dict:
        x = item["x"]
        p = self.species.probabilities(x)
        crow, others = p[:, self.species.crow], np.where(self.species.corvid, 0, p).max(axis=1)
        corvid, raptor = p[:, self.species.corvid].max(axis=1), p[:, self.species.raptor].max(axis=1)
        rival = np.where(np.arange(p.shape[1]) == self.species.crow, 0, p).max(axis=1)
        clean, quiet = (corvid >= 0.25) & (raptor < 0.05), corvid < 0.05
        return {
            "start": item["start"] / BANK_RATE, "energy": item["energy"], "crow": crow, "corvid": corvid,
            "rival": rival, "other": others, "begging": self.heads.begging(x), "rattle": self.heads.rattle(x),
            "company": self.heads.company(x),
            "recording_begging": float(self.heads.begging(x[clean].mean(0, keepdims=True))[0]) if clean.any() else None,
            "quiet_begging": float(self.heads.begging(x[quiet].mean(0, keepdims=True))[0]) if quiet.any() else None,
            "crow_mean": x[clean].mean(0) if clean.any() else None,
            "quiet_mean": x[quiet].mean(0) if quiet.any() else None,
        }


def main() -> None:
    sys.path.insert(0, str(REPO / "crowgpt" / "src"))
    from crowgpt.progress import Run

    wanted = {r["id"] for r in load()}
    scorer, scored = WindowScorer(), {}
    blocks = sorted(BANK.glob("[0-9]*-*.pkl"))
    with Run("0325 crow calendar windows", ["score"]).stage("score") as stage:
        for done, path in enumerate(blocks, 1):
            for item in pickle.loads(path.read_bytes()):
                if item["id"] in wanted:
                    scored[item["id"]] = scorer.score(item)
            stage.update(done, len(blocks))
    target = OUT / "windows.pkl"
    partial = target.with_suffix(f".{os.getpid()}.tmp")
    partial.write_bytes(pickle.dumps({"scores": scored, "begging_cut": scorer.heads.begging_cut,
                                      "begging_training": sorted(scorer.heads.begging_training)}, protocol=5))
    partial.replace(target)
    print(len(scored), scorer.heads.begging_cut)


if __name__ == "__main__":
    main()
