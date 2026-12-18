"""Five labeled field examples. Store the local waveforms only in the data directory."""

from ledger import OUT, YEARS  # isort: skip

import base64
import io
import json
import wave
from dataclasses import dataclass

import numpy as np
import soundfile as sf
from choruses import participants
from confidence import OUT as SCREEN
from double import OUT as DOUBLE
from extract import SR, clip, levels
from held import archive
from identities import detected, subset
from match_calls import check
from paired_voice import best
from PIL import Image
from rooks import SECOND, SOURCE
from scipy.signal import butter, resample_poly, sosfiltfilt
from stream import OUT as CONTINUOUS
from wavebank import OUT as MIXED

RATE = 24000
BARE = butter(3, 240, fs=SR, btype="highpass", output="sos")
# Indices into fixed per-colony prediction tables, never file paths.
TURNS = [(2020, (9, 10, 11)), (2022, (41, 42, 43)), (2020, (4584, 4585))]
OVERLAPS = [(2020, 85), (2022, 85)]


@dataclass
class Example:
    stem: str
    refs: list
    labels: list
    names: list
    model: str
    channel: int | None = None


def exchanges(files, groups):
    screen = archive(SCREEN / "candidates.npz")
    data = detected(CONTINUOUS)
    batches = {}
    for year in YEARS:
        part = subset(data, year)
        raw = {k: files[year][k] for k in np.unique(part["stem"])}
        _, true, starts = check(groups[year], raw, part)
        keep = np.char.startswith(screen["date"], str(year))
        batches[year] = (
            part,
            true,
            starts,
            {k: screen[k][keep] for k in ("names", "pairs", "quality", "right")},
        )
    for year, keys in TURNS:
        g = groups[year]
        part, true, starts, links = batches[year]
        pairs = links["pairs"][list(keys), :2]
        predicted = links["names"][list(keys)]
        np.testing.assert_array_equal(pairs[:-1, 1], pairs[1:, 0])
        np.testing.assert_array_equal(predicted[:-1, 1], predicted[1:, 0])
        target = np.r_[pairs[:, 0], pairs[-1, 1]]
        assert np.all(links["quality"][list(keys)] >= 0.5)
        assert (true[target] >= 0).all()
        stem = part["stem"][target[0]]
        marks = files[year][stem]
        birds = [g.names[j] for j in true[target]]
        labels = [g.names[j] for j in np.r_[predicted[:, 0], predicted[-1, 1]]]
        indices = [
            next(i for i, m in enumerate(marks) if m.start == starts[j] and m.name == name)
            for j, name in zip(target, birds)
        ]
        assert np.all(np.diff(indices) == 1)
        yield Example(stem, indices, birds, labels, "stream")


def duet(files, groups):
    features = archive(DOUBLE / "features.npz")
    for year, key in OVERLAPS:
        g = groups[year]
        rows = np.flatnonzero(np.char.startswith(features["stem"], str(year)))
        i = rows[key]
        stem = features["stem"][i]
        marks = files[year][stem]
        j = next(j for j, m in enumerate(marks) if m.start == features["start"][i] and m.name == "Pls")
        names = participants(g, marks[j])
        np.testing.assert_array_equal(names, features["names"][i])
        assert marks[j].end == features["end"][i] and len(names) == 2
        guesses = best(archive(MIXED / f"pred-{year}.npz")["mixed"])[key]
        yield Example(
            stem,
            [j],
            [g.names[t] for t in names],
            [g.names[t] for t in guesses],
            "overlap",
            int(features["mic"][i]),
        )


def data_uri(content, kind):
    return "data:" + kind + ";base64," + base64.b64encode(content).decode("ascii")


def audio(waveform):
    signal = np.round(waveform * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(signal.tobytes())
    return buf.getvalue()


def spectrum(y):
    """The horizontal axis covers the full audio span, including the short fades."""
    columns = 760
    window = 720
    source = np.pad(y, (window // 2, window // 2))
    offsets = ((np.arange(columns) + 0.5) * len(y) / columns).astype(int)
    frames = np.lib.stride_tricks.sliding_window_view(source, window)[offsets]
    energy = np.abs(np.fft.rfft(frames * np.hanning(window), axis=1))[:, :241]
    db = 20 * np.log10(np.maximum(1e-8, energy / energy.max()))
    ramp = np.array(
        [
            [14, 32, 43],
            [21, 57, 71],
            [38, 112, 121],
            [85, 181, 152],
            [201, 222, 164],
            [255, 206, 116],
            [255, 249, 207],
        ]
    )
    bins = np.linspace(-57, 0, 16)
    rgb = np.stack([np.interp(bins, np.linspace(-57, 0, len(c)), c) for c in ramp.T], axis=-1)
    index = np.rint(np.interp(db, bins, np.arange(len(bins)))).astype("uint8")
    image = Image.fromarray(np.flipud(index.T))
    image.putpalette(rgb.astype("uint8").ravel().tolist())
    buf = io.BytesIO()
    image.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def render(x, marks):
    rows = [marks[k] for k in x.refs]
    prior = max((m.end for m in marks[: x.refs[0]]), default=0)
    stop = rows[-1].end
    next_mark = marks[x.refs[-1] + 1].start if x.refs[-1] + 1 < len(marks) else stop + 100000
    pad = min(rows[0].start - prior, next_mark - stop, 100000)
    assert pad >= 0
    left = rows[0].start - pad
    right = stop + pad
    with sf.SoundFile(SOURCE / "audio" / (x.stem + ".flac")) as tape:
        assert tape.samplerate == SR
        right = min(right, round(len(tape) / SR * SECOND))
        data = clip(tape, left, right)
    mic = int(levels(data).argmax()) if x.channel is None else x.channel
    y = resample_poly(sosfiltfilt(BARE, data[:, mic]), 1, 2)
    fade = np.linspace(0, 1, RATE // 100)
    y[: len(fade)] *= fade
    y[-len(fade) :] *= fade[::-1]
    y *= 0.86 / np.max(np.abs(y))
    assert np.isfinite(y).all()
    tags = [[(m.start - left) / SECOND, (m.end - left) / SECOND] for m in rows]
    body = audio(y)
    with wave.open(io.BytesIO(body), "rb") as f:
        assert f.getnframes() == len(y) and abs(f.getnframes() / RATE - (right - left) / SECOND) < 0.0001
    return (
        {
            "year": int(x.stem[:4]),
            "model": x.model,
            "ref": x.labels,
            "pred": x.names,
            "segments": tags,
            "length": len(y) / RATE,
            "audio": data_uri(body, "audio/wav"),
            "image": data_uri(spectrum(y), "image/png"),
        },
        body,
    )


def examples(files, groups):
    OUT.mkdir(exist_ok=True, parents=True)
    result = []
    manifest = []
    for k, case in enumerate([*exchanges(files, groups), *duet(files, groups)]):
        year = int(case.stem[:4])
        row, body = render(case, files[year][case.stem])
        result.append(row)
        manifest.append((case.stem, case.refs))
        (OUT / f"example-{k + 1}.wav").write_bytes(body)
    assert [t["ref"] == t["pred"] for t in result] == [True, True, False, True, False]
    (OUT / "example-key.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return result


if __name__ == "__main__":
    from rooks import load

    for r in examples(*load()):
        print(r["model"], r["ref"], r["pred"], r["length"], len(r["audio"]), len(r["image"]))
