"""Acoustic windows relative to verified meeting intervals."""

import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import sosfilt
from touch import HERE, OUT, annotated

sys.path.insert(0, str(HERE.parent / "0246-nest-soundscapes"))

# isort: split
from landmarks import Run
from panels import spectrogram
from replicate import AUDIO
from windows import PASS, SR, decode, records


def clips(k):
    if k == 2:
        assert (HERE / "LOCK.md").is_file()
    assert (HERE / "visual.json").is_file()
    from replicate import VERSION as SECOND
    from windows import OUT as DEV
    from windows import VERSION as FIRST

    d, version = (DEV, FIRST) if k == 1 else (AUDIO, SECOND)
    return records(annotated(k), d, version)


def cached(k):
    g = clips(k)
    with Run(f"0250 contact sound {k}", ["read"]).stage("read") as stage:
        for j, r in enumerate(g, 1):
            if not r["missing"]:
                dest = OUT / f"d{k}-{r['no']:03}.npy"
                if not dest.exists():
                    x = decode(r["clip"].audio)
                    tmp = dest.with_suffix(".tmp.npy")
                    np.save(tmp, x)
                    tmp.replace(dest)
                r["wave"] = np.load(dest, mmap_mode="r")
                assert (
                    abs(
                        len(r["wave"]) / SR - r["clip"].duration_s - r["duration_error"]
                    )
                    < 1e-4
                )
                # Video time = audio time plus the stream offset.
                r["dt"] = float(np.nan_to_num(r["stream_offset"]))
            stage.update(j, len(g))
    return [r for r in g if not r["missing"]]


def around(r, t, a=-1.6, b=2.4):
    x = r["wave"]
    i = round((t - r["dt"] + a) * SR)
    j = i + round((b - a) * SR)
    y = x[max(i, 0) : j]
    return np.pad(y, (max(0, -i), max(0, j - len(x))))


def sheets(k):
    g = cached(k)
    print(
        "clips",
        [(r["no"], int(r["dt"] * 1000), round(r["duration_error"], 2)) for r in g],
    )
    h = [(r, z) for r in g for z in r["touch"] if z["grade"] == "I"]
    w, height = 788, 160
    f = ImageFont.truetype("DejaVuSans-Bold.ttf", 12)
    for start in range(0, len(h), 16):
        rows = h[start : start + 16]
        page = Image.new(
            "RGB", (w * 2, ((len(rows) + 1) // 2) * (height + 19)), "#111722"
        )
        draw = ImageDraw.Draw(page)
        for j, (r, z) in enumerate(rows):
            a, b = z["on"], z["off"]
            x = around(r, a)
            e = sosfilt(PASS, x).reshape(-1, 480)
            db = 10 * np.log10(np.percentile(np.mean(e**2, 1), 98) + 1e-13)
            img = spectrogram(x, w - 4, height, top=7000, db=db - 14)
            l = (j % 2) * w
            v = (j // 2) * (height + 19)
            page.paste(img, (l, v + 17))
            draw.text(
                (l + 8, v), str(z["seqs"]) + f"   {db:.1f} dB", font=f, fill="#f6b94a"
            )
            s = l + round((w - 4) * 0.4)
            t = min(l + w - 4, s + round((w - 4) * (b - a) / 4))
            draw.rectangle((s, v + 4, t, v + 14), fill="#ec5176")
            for p in [s, t]:
                draw.line((p, v + 14, p, v + 21), fill="white")
        page.save(OUT / f"onsets-{k}-{start // 16}.png")
    return len(h)


if __name__ == "__main__":
    print(sheets(int(sys.argv[1])))
