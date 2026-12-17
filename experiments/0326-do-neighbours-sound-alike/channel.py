"""What distance and a dull microphone do to the seven measures of the same calls."""

import json

import numpy as np
from calls import NAMES, SR, CallFinder, CallMeter
from catalogue import OUT
from measure import Excerpt, jobs, load
from scipy.signal import fftconvolve, firwin2

SAMPLE = 400


def tilt(slope):
    """A filter falling by `slope` dB per octave above 1 kHz."""
    hz = np.linspace(0, SR / 2, 257)
    gain = 10 ** (-slope * np.maximum(0, np.log2(np.maximum(hz, 1) / 1000)) / 20)
    return firwin2(257, hz, gain, fs=SR)


def echo(rng, seconds=0.5, level=0.25):
    """A diffuse tail 12 dB below the direct sound, fading over half a second."""
    n = int(SR * seconds)
    tail = rng.normal(size=n) * 10 ** (-3 * np.arange(n) / n)
    tail *= level / np.sqrt(np.sum(tail**2))
    tail[0] = 1
    return tail


def main():
    rng = np.random.default_rng(5)
    finder, meter = CallFinder(), CallMeter()
    todo = jobs()
    changes = {"duller by 6 dB per octave": tilt(6), "brighter by 6 dB per octave": tilt(-6)}
    changes["echo 12 dB down"] = echo(rng)
    rows = {name: [] for name in changes}
    for k in rng.choice(len(todo), SAMPLE, replace=False):
        y, peaks = load(todo[k]["id"], "calls"), todo[k]["peaks"]
        before = Excerpt(y, peaks, finder)
        if not before.usable:
            continue
        first = np.nanmedian(before.measures(meter), 0)
        for name, response in changes.items():
            mode = "full" if "echo" in name else "same"
            heard = fftconvolve(y, response, mode=mode)[: len(y)]
            after = Excerpt(heard.astype("f4"), peaks, finder)
            if after.usable:
                rows[name].append((first, np.nanmedian(after.measures(meter), 0)))
    out = {}
    for name, pairs in rows.items():
        a, b = (np.array([p[i] for p in pairs]) for i in (0, 1))
        out[name] = {"recordings": len(pairs)}
        for j, measure in enumerate(NAMES):
            have = ~np.isnan(a[:, j] + b[:, j])
            x, z = a[have, j], b[have, j]
            out[name][measure] = {
                "shift_in_sd": round(float((z - x).mean() / x.std()), 3),
                "correlation": round(float(np.corrcoef(x, z)[0, 1]), 3),
            }
    (OUT / "channel.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
