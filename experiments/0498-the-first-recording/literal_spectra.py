import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0494-did-they-hear-it-before"))
import rule_log as rl  # isort: skip

import io

import numpy as np

Run = rl.Run
OUT = rl.ll.DATA / "experiments" / HERE.name
SOURCE = rl.ll.SOURCE

import pickletools


def literal(buf, total):
    """Only parse bytes and literal strings in the hash-checked table. No object reconstruction."""
    matrices = {}
    nums = []
    for op, x, offset in pickletools.genops(buf):
        if op.name == "BYTEARRAY8":
            if len(x) != 196 * 350 * 8 or len(nums) >= 2:
                raise ValueError("Unexpected buffer")
            start = offset + 9
            assert buf[start : start + len(x)] == x
            nums.append(np.frombuffer(x, dtype="<f8").reshape(196, 350))
        if op.name in ("SHORT_BINUNICODE", "BINUNICODE") and x.endswith(".wav"):
            name = Path(x).stem
            if name in matrices or len(nums) != 2 or not np.array_equal(nums[0], nums[1]):
                raise ValueError("Duplicate name or mismatched copies")
            if not np.isfinite(nums[0]).all():
                raise ValueError("Unexpected value")
            matrices[name] = nums[0]
            nums = []
    if nums or len(matrices) != total:
        raise ValueError("Incomplete table")
    return matrices


def main():
    import h5py

    out = {}
    with rl.ll.archive() as z:
        for name, n in (("DC", 40), ("Te", 70), ("Th", 40)):
            raw = z.read(rl.ll.member(z, "data/acoustic_confusion/ConfusingCallTable" + name))
            with h5py.File(io.BytesIO(raw), "r") as f:
                (key,) = f.keys()
                (obj,) = [v for v in f[key].values() if v.dtype.kind == "O"]
                assert len(obj) == 1
                values = literal(obj[0].tobytes(), n)
                assert all(k.startswith(name + "_") for k in values)
                out.update(values)
    assert len(out) == 150
    OUT.mkdir(exist_ok=True, parents=True)
    np.savez(OUT / "spectra.npz", name=np.array(list(out)), spectrum=np.stack(list(out.values())))
    print(len(out))


if __name__ == "__main__":
    main()
