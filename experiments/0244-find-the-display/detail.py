"""Second silent reading of uncertain movements before joining sound scores."""

from concurrent.futures import ThreadPoolExecutor

from blind import (
    OUT,
    ClipIndex,
    Image,
    ImageDraw,
    Run,
    crop,
    font,
    frame_grid,
    library,
    order,
)

DETAIL = [
    4,
    22,
    23,
    40,
    41,
    46,
    98,
    120,
    125,
    133,
    145,
    154,
    161,
    172,
    173,
    185,
    188,
    215,
    219,
    232,
    250,
    264,
    267,
    277,
    283,
    287,
    299,
    300,
    302,
    308,
    310,
    315,
    316,
    322,
    324,
    333,
    338,
    370,
    371,
    378,
    390,
    394,
    397,
    399,
    402,
    406,
    420,
    458,
]
W, H = 204, 146


def zoom(r):
    z = ClipIndex.of(r["key"])
    # At 8 Hz the central eight frames lie within +/- 0.5 s.
    x = frame_grid(r["key"], r["t"] - 1, 2, 16, 1200, 900)
    assert len(x) == 16
    canvas = Image.new("RGB", (8 * W, 2 * (H + 15)), "#142433")
    d = ImageDraw.Draw(canvas)
    for j, frame in enumerate(x):
        t = r["t"] + (j - 7.5) / 8
        y = (
            Image.fromarray(frame)
            .crop(crop(z, t, 1200, 900))
            .resize((W, H), Image.Resampling.LANCZOS)
        )
        l = (j % 8) * W
        h = (j // 8) * (H + 15)
        if 4 <= j < 12:
            d.rectangle((l, h, l + W - 1, h + 14), fill="#784621")
        d.text((l + 3, h), f"{r['no']:03}    {j + 1}", font=font(12), fill="#ffeecc")
        canvas.paste(y, (l, h + 15))
    return canvas


def main():
    a = order()
    p = OUT / "closer"
    p.mkdir(exist_ok=True)
    library()
    with (
        Run("0244 detail", ["crop"]).stage("crop") as stage,
        ThreadPoolExecutor(4) as pool,
    ):
        for start in range(0, len(DETAIL), 5):
            v = [a[j - 1] for j in DETAIL[start : start + 5]]
            path = p / f"{start // 5 + 1:02}.jpg"
            part = list(pool.map(zoom, v))
            w, h = part[0].size
            out = Image.new("RGB", (w, len(part) * (h + 4)), "#346c75")
            for j, r in enumerate(part):
                out.paste(r, (0, j * (h + 4)))
            out.save(path, quality=94)
            stage.update(start + len(v), len(DETAIL))


if __name__ == "__main__":
    main()
