"""Check the rendered notebook against the raw recordings, without running a browser."""

import base64
import io
import json
import zipfile
from pathlib import Path

import listening_book as b
import numpy as np
import soundfile as sf
from PIL import Image


def verify():
    html = (b.OUT / "index.html").read_text()
    raw = html.split('<script type="application/json" id="dataset">')[1].split("</script>")[0]
    data = json.loads(raw)
    clips = data["clips"]
    files = b.flattened(data["modes"], data["night"])
    library = b.sic.library()
    names = {}
    for r in files:
        file = r["file"]
        key = b.sic.decode(file["name"], library)
        j = file["clip"]
        if j is None:
            assert not key.start
        else:
            assert names.setdefault(j, key.start) == key.start
    assert set(names) == set(range(len(clips)))
    assert len(set(names.values())) == len(clips)
    error = 0
    with b.ak.archive() as adult, zipfile.ZipFile(b.ak.SOURCE / "young.zip") as young:
        for j, c in enumerate(clips):
            path = names[j]
            assert Path(path).name == c["name"]
            z = adult if path in adult.NameToInfo else young
            stereo, rate = sf.read(io.BytesIO(z.read(path)), always_2d=True)
            assert rate == data["rate"] == 44100 and len(stereo) == c["length"]
            source = stereo[: round(0.65 * rate)].mean(axis=1)
            clip, sr = sf.read(io.BytesIO(base64.b64decode(c["audio"], validate=True)))
            assert sr == rate and len(clip) == c["frames"] == len(source)
            scale = 2 * np.max(np.abs(source))
            err = np.max(np.abs((source / scale - clip)[110:-110]))
            assert err <= 1 / 32768
            error = max(error, err)
            with Image.open(io.BytesIO(base64.b64decode(c["spec"], validate=True))) as img:
                img.load()
                assert img.width > 0 and img.height == 233
    print(
        len(files),
        "records,",
        len(clips),
        "clips and spectra, largest error in PCM steps",
        error * 32768,
    )


if __name__ == "__main__":
    verify()
