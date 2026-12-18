"""Apply the 0362 models to the listener's own times, including false alarms."""

from twotimes import YEARS, args, splits  # isort: skip

import numpy as np
import soundfile as sf
import torch
from crowgpt.progress import Run
from extract import SR, clip, levels
from held import save
from mixtures import predict
from rooks import load
from train import MODES, reload_model
from wavebank import OUT as MODELS
from wavebank import prepare


def clips(audio, spans):
    with sf.SoundFile(audio) as f:
        assert f.samplerate == SR
        for start, end, confidence in spans:
            raw = clip(f, int(start), int(end))[:, :4]
            mic = int(levels(raw).argmax())
            yield prepare(raw[:, mic]), mic, confidence


def guess(waves, mapping, year, n, mode, dev):
    out = np.zeros((len(waves), n), "f")
    count = np.zeros(len(waves), int)
    for k, ids in enumerate(mapping):
        if len(ids) == 0:
            continue
        model = reload_model(MODELS / f"{year}-{mode}-{k}.pt", n)
        out[ids] += predict(model, [waves[i] for i in ids])
        count[ids] += 1
    assert (count == (1 if dev else 4)).all()
    return out / count[:, None]


def main():
    torch.set_num_threads(3)
    batch = args()
    sizes = {k: g.size for k, g in load()[1].items()}
    partition = list(splits(batch))
    run = Run("0369 Name unmarked pairs " + batch.dest.name, ["waves", "identities"])
    tables = {}
    with run.stage("waves") as stage:
        done = 0
        for year in YEARS:
            rows = []
            samples = []
            for s in batch.stems:
                if int(s[:4]) != year:
                    continue
                spans = np.load(batch.dest / "spans" / (s + ".npy"), allow_pickle=False)
                for j, (v, mic, confidence) in enumerate(clips(batch.audio / (s + ".flac"), spans)):
                    rows.append((s, int(spans[j, 0]), int(spans[j, 1]), confidence, mic))
                    samples.append(v)
                done += 1
                stage.update(done, len(batch.stems))
            cols = ("stem", "start", "end", "peak", "mic")
            types = (str, int, int, float, int)
            data = {
                key: np.array([v[i] for v in rows], dtype=dtype)
                for i, (key, dtype) in enumerate(zip(cols, types))
            }
            tables[year] = data, samples
    with run.stage("identities") as stage:
        for j, year in enumerate(YEARS):
            data, samples = tables[year]
            mapping = [np.flatnonzero(np.isin(data["stem"], test)) for _, _, test in partition]
            for i, mode in enumerate(MODES):
                data[mode] = guess(samples, mapping, year, sizes[year], mode, batch.dev)
                stage.update(j * len(MODES) + i + 1, len(YEARS) * len(MODES))
            save(batch.dest / f"blind-{year}.npz", data)
            print(year, len(samples), "proposals")


if __name__ == "__main__":
    main()
