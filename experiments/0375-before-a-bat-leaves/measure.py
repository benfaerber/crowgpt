"""Read only the verified matched files. Keep outcomes out of the feature file."""

from interactions import FS, OUT, WINDOW, sample  # isort: skip

import hashlib
import io
import wave
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from acoustics import pooled, timing
from crowgpt.progress import Run
from timing import duty

DATA_FILE = OUT / "features.npz"


def load_pcm(buf, digest):
    if hashlib.sha256(buf).hexdigest() != digest:
        raise ValueError("Corrupted recording")
    with wave.open(io.BytesIO(buf)) as f:
        if (f.getnchannels(), f.getframerate(), f.getsampwidth()) != (1, FS, 2):
            raise ValueError("Expected mono 16 bit PCM at 250 kHz")
        n = f.getnframes()
        x = np.frombuffer(f.readframes(n), dtype="<i2")
        if len(x) != n:
            raise ValueError("Truncated wave")
    return x


def windows(v, x):
    """Annotation and detector starts were converted from one-based in reconstruct()."""
    i = v.onset
    if not (0 <= v.lo <= i < i + WINDOW <= v.hi <= len(x)):
        raise ValueError(f"Bad bounds on {v.number}")
    main = x[i : i + WINDOW]
    if np.ptp(main.astype(int)) == 0:
        raise ValueError(f"Constant signal on {v.number}")
    left = i - FS * 120 // 1000
    right = i - FS * 20 // 1000
    before = left >= v.lo and not any(a < right and b > left for a, b in v.spans)
    longer = i + 2 * WINDOW <= v.hi
    return {
        "number": v.number,
        "primary": pooled(main),
        "early40": pooled(main[: FS * 40 // 1000]),
        "early100": pooled(main[: FS // 10]),
        "first500": pooled(x[i : i + 2 * WINDOW]) if longer else np.full(80, np.nan),
        "last250": pooled(x[v.hi - WINDOW : v.hi]),
        "before": pooled(x[left:right]) if before else np.full(80, np.nan),
        "level": timing(main, v.short)[3:],
        "timing": duty(v.short),
        "clipped": float(np.mean((main == -32768) | (main == 32767))),
        "digest": hashlib.sha256(main.tobytes()).hexdigest(),
    }


def process(job):
    v, path, digest = job
    pcm = load_pcm(path.read_bytes(), digest)
    return windows(v, pcm)


def assemble(rows):
    data = {k: np.stack([r[k] for r in rows]) for k in rows[0]}
    if len(set(data["digest"])) != len(rows):
        raise ValueError("Duplicate primary window")
    for key in ("primary", "early40", "early100", "last250", "level", "timing"):
        if not np.isfinite(data[key]).all():
            raise ValueError(f"Invalid values in {key}")
    return data


def main():
    run = Run("0375 Verify and measure early audio", ["records", "audio"])
    with run.stage("records") as stage:
        records = sample()
        ledger = (OUT / "sha256.txt").read_text().splitlines()
        files = {name: sha for sha, name in (row.split("  ") for row in ledger)}
        assert len(ledger) == len(files) == len(set(files.values())) == len(records)
        jobs = []
        for v in records:
            name = "audio/" + v.folder + "/" + v.filename
            jobs.append((v, OUT / name, files[name]))
        stage.update(1, 1)
    with run.stage("audio") as stage:
        rows = []
        with ProcessPoolExecutor(max_workers=4) as pool:
            for i, data in enumerate(pool.map(process, jobs, chunksize=6)):
                rows.append(data)
                if i % 25 == 0:
                    stage.update(i + 1, len(jobs))
        combined = assemble(rows)
        print(
            "recordings",
            len(rows),
            "background",
            np.isfinite(combined["before"][:, 0]).sum(),
            "500ms",
            np.isfinite(combined["first500"][:, 0]).sum(),
            "clipping max",
            combined["clipped"].max(),
        )
        tmp = DATA_FILE.with_suffix(".part.npz")
        np.savez_compressed(tmp, **combined)
        tmp.replace(DATA_FILE)
        stage.update(len(rows), len(rows))


if __name__ == "__main__":
    main()
