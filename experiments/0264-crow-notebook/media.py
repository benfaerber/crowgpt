"""Create a few short, labeled local diagnostics with comparable sound levels."""

import base64
import hashlib
import io
import json
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from examples import OUT, SR, WINDOW, Run, by, candidates, development, spectra
from PIL import Image
from scipy.fft import rfft
from scipy.ndimage import gaussian_filter
from scipy.signal import resample_poly

# isort: split
from marked import read
from patches import HOP
from spectrum import STEP, TAPER, WIN, describe, frames
from windows import decode

LEAD = 0.60
SPAN = 1.65
LENGTH = round(SPAN * SR)
OPTIONS = [
    (
        1,
        147,
        "An open bill on the ledge",
        "The bird on the left reaches toward the one holding a round object. In the comparison, the birds stand apart. Several narrow bands show up in the highlighted part of the display.",
    ),
    (
        1,
        200,
        "Same ledge, opposite result",
        "A bird on the right flutters and opens its bill. The sound rule scores the comparison higher. This recording and the first one came from the same uploader. Other birds are nearby.",
    ),
    (
        2,
        239,
        "A close match in volume",
        "The bird on the right flutters toward the other bird on the pavement. The comparison comes from the same shot, about four seconds later. Both sounds have some intermediate bands.",
    ),
    (
        2,
        341,
        "A display without contact",
        "The bird on the right opens its bill repeatedly toward its neighbor. Both excerpts have a weak score. The direction of the difference is wrong, and the apparent caller is uncertain.",
    ),
]


def uri(kind, raw):
    return "data:" + kind + ";base64," + base64.b64encode(raw).decode("ascii")


def wav(x, gain):
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        a = np.clip(np.rint(x * gain * 32767), -32767, 32767).astype("<i2")
        f.writeframes(a.tobytes())
    return out.getvalue()


def span(x, pos):
    a = pos - round(SR * LEAD)
    b = a + LENGTH
    result = np.pad(x[max(0, a) : b], (max(0, -a), max(0, b - len(x))))
    assert len(result) == LENGTH and np.array_equal(
        result[round(SR * LEAD) : round(SR * LEAD) + WINDOW], x[pos : pos + WINDOW]
    )
    return result


def movie(r, t, sound):
    # Frame rate affects display precision. The analysis always uses the
    # uncompressed decoded audio, before the short listening copy.
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-threads",
        "1",
        "-filter_threads",
        "1",
        "-ss",
        f"{t - LEAD:.6f}",
        "-i",
        r["clip"].video,
        "-f",
        "wav",
        "-i",
        "pipe:0",
        "-t",
        str(SPAN),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-vf",
        "setpts=PTS-STARTPTS,fps=24,scale=640:360:force_original_aspect_ratio=decrease:flags=lanczos,pad=640:360:(ow-iw)/2:(oh-ih)/2:color=0x111c26,setsar=1",
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "2",
        "-c:v",
        "libvpx-vp9",
        "-b:v",
        "0",
        "-crf",
        "27",
        "-deadline",
        "good",
        "-cpu-used",
        "4",
        "-c:a",
        "libopus",
        "-b:a",
        "96k",
        "-f",
        "webm",
    ]
    # A seekable destination writes the index and duration for the viewer.
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        dest = Path(tmp) / "scene.webm"
        subprocess.run(
            cmd + [dest], input=sound, capture_output=True, check=True, timeout=45
        )
        data = dest.read_bytes()
    assert len(data) > 1000
    return data


def chart(x, reference):
    # 32 ms Hann, 2.5 ms steps, 10 Hz bins, drawn in original time coordinates.
    y = resample_poly(x.astype(float), 1, 4)
    v = np.lib.stride_tricks.sliding_window_view(np.pad(y, (WIN // 2, WIN // 2)), WIN)[
        ::30
    ]
    p = np.abs(rfft(v * TAPER, n=1200, axis=1)[:, :451]) ** 2
    z = 10 * np.log10(gaussian_filter(p, (0.55, 1.0)) + 1e-15)
    if reference is None:
        return float(np.percentile(z, 99.96))
    scale = np.clip((z - reference + 54) / 54, 0, 1)
    stops = [0.0, 0.26, 0.55, 0.80, 1.0]
    colors = np.array(
        [[15, 27, 42], [20, 42, 63], [26, 95, 120], [93, 201, 198], [255, 237, 171]]
    )
    arr = np.stack([np.interp(scale, stops, k) for k in colors.T], 2)
    img = Image.fromarray(arr.transpose(1, 0, 2)[::-1].astype("u1"))
    f = io.BytesIO()
    img.save(f, format="PNG", optimize=True)
    return uri("image/png", f.getvalue())


def young():
    eligible = []
    for v in by(
        [r for r in development() if r["age"] == "juvenile"], "bird", "date"
    ).values():
        for a in v:
            for b in v:
                if (
                    a["label"] != "beg"
                    or b["label"] != "call"
                    or abs(a["db"] - b["db"]) > 1
                ):
                    continue
                eligible.append((a, b))
    a, b = max(eligible, key=lambda p: p[0]["strong"] - p[1]["strong"])
    xs = [span(read(r, SR), r["pos"] * HOP) for r in (a, b)]
    return xs, {"db": [a["db"], b["db"]], "score": [a["strong"], b["strong"]]}


def render(xs, c, tag, desc, r=None):
    peak = max(np.max(abs(x)) for x in xs)
    gain = 0.72 / max(peak, 1e-8)
    ref = max(chart(x, None) for x in xs)
    result = []
    hashes = []
    for k, x in enumerate(xs):
        y = x[round(SR * LEAD) : round(SR * LEAD) + WINDOW]
        z = frames(y)
        s = describe(z)
        assert abs(c["score"][k] - s["strong"]) < 2e-5
        audio = wav(x, gain)
        hashes.append(hashlib.sha256(audio).hexdigest())
        if r is None:
            media = uri("audio/wav", audio)
        else:
            data = movie(r, c["time"][k], audio)
            media = uri("video/webm", data)
        # A frame may qualify by its mean even with one weak intermediate band.
        mask = (z["middle"] > 3) & (z["regular"] > 3)
        result.append(
            {
                "media": media,
                "spectrogram": chart(x, ref),
                "hz": z["hz"].tolist(),
                "mask": mask.astype(int).tolist(),
                "frame": WIN / 24000,
                "hop": STEP / 12000,
                "score": float(s["strong"]),
                "db": float(c["db"][k]),
                "display": k == 0,
            }
        )
    return {
        "title": tag,
        "summary": desc,
        "video": r is not None,
        "lead": LEAD,
        "window": WINDOW / SR,
        "duration": SPAN,
        "rows": result,
        "review": None if r is None else [r["deck"], r["no"]],
        "sha": hashes,
        "rank": None if r is None else c["rank"],
    }


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    g = {(r["deck"], r["no"]): (r, c) for r, c in candidates(spectra())}
    rows = []
    with Run("0264 Short labeled examples", ["render"]).stage("render") as stage:
        for i, (k, n, title, desc) in enumerate(OPTIONS, 1):
            r, c = g[k, n]
            audio = decode(r["clip"].audio)
            xs = [span(audio, round(r["t"][ix] * SR)) for ix in c["ix"]]
            z = render(xs, c, title, desc, r)
            print(title, z["rank"], [len(x["media"]) for x in z["rows"]], flush=True)
            rows.append(z)
            stage.update(i, len(OPTIONS) + 1)
        xs, c = young()
        rows.append(
            render(
                xs,
                c,
                "One young crow, two call types",
                "Audio only. One marked juvenile on the same day, in two different recordings. The observer labeled the first sound begging and the second an ordinary call. This pair was chosen to illustrate a large contrast.",
            )
        )
        stage.update(len(OPTIONS) + 1, len(OPTIONS) + 1)
    assert len({h for z in rows for h in z["sha"]}) == len(rows) * 2
    (OUT / "media.json").write_text(json.dumps(rows, allow_nan=False))


if __name__ == "__main__":
    main()
