import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0524-whose-voice-overlaps"))
import collisions as co  # isort: skip
import numpy as np

Run = co.Run

sys.path.insert(0, str(HERE.parent / "0531-measuring-the-room"))
import travel as tr  # isort: skip
from scipy import ndimage, optimize

M = tr.MICS
I, J = tr.PI, tr.PJ
G = np.eye(5)[I] - np.eye(5)[J]
OUT = co.ROOT.parent.parent / "experiments" / HERE.name


def offsets(c, d):
    k = np.arange(-25, 26)
    y = tr.lookup(c, d[:, None, :] + k[:, None]).mean(0)
    mx = k[y.argmax(0)]
    beta = np.linalg.lstsq(G[:, 1:], mx, rcond=None)[0]
    return np.r_[0, beta]


def cds(cc, t):
    """Value and derivative of piecewise cubic interpolation about a signed lag."""
    y = np.clip(t + tr.LAG, 1.0, 2 * tr.LAG - 1.001)
    k = np.floor(y).astype(int)
    x = y - k
    table = cc.reshape(-1)
    i = k + np.arange(k.size).reshape(k.shape) * cc.shape[-1]
    a, b, c, d = table[i - 1], table[i], table[i + 1], table[i + 2]
    u = 0.5 * (c - a)
    v = a - 2.5 * b + 2 * c - 0.5 * d
    w = 0.5 * (-a + 3 * b - 3 * c + d)
    return b + x * (u + x * (v + x * w)), u + x * (2 * v + 3 * x * w)


def estimate(cc, points, original, mode, scale=tr.SCALE):
    # Unknown locations are measured in acoustic samples here to condition the fit.
    def decode(z):
        p = M.copy()
        if mode == "clock":
            s = np.r_[0, z]
        else:
            p = p + z[:15].reshape(5, 3) / scale
            s = np.zeros(5) if mode == "array" else np.r_[0, z[15:]]
        return p, s

    if mode == "array":
        z = np.zeros(15)
    elif mode == "clock":
        z = original[1:].copy()
    else:
        z = np.r_[np.zeros(15), original[1:]]
    history = []
    for smooth in (2.0, 1.0, 0.4, 0.0):
        c = ndimage.gaussian_filter1d(cc, smooth, axis=2) if smooth else cc

        def objective(z, c=c):
            m, shift = decode(z)
            arr = (m[None] - points[:, None]) * scale
            l = np.linalg.norm(arr, axis=-1)
            lag = (l + shift) @ G.T
            values, dv = cds(c, lag)
            dmic = dv @ G
            loc = np.sum(dmic[:, :, None] * arr / np.maximum(l[:, :, None], 1.0e-12), axis=0)
            clk = dmic.sum(0)[1:]
            der = {"array": loc.ravel(), "clock": clk, "both": np.r_[loc.ravel(), clk]}[mode]
            penalty = 1.0e-6
            return -values.mean() + penalty * (z @ z), -der / values.size + 2 * penalty * z

        fitted = optimize.minimize(
            objective,
            z,
            method="L-BFGS-B",
            jac=True,
            bounds=[(-17.0, 17.0)] * len(z),
            options={"maxiter": 120, "ftol": 1e-11, "gtol": 1e-8},
        )
        z = fitted.x
        history.append([bool(fitted.success), float(-fitted.fun)])
    return (*decode(z), history)


def calibrate(z, train, band="wide"):
    mask = train & (z["shared"] < -0.010)
    c = z[band][mask]
    pos = z["poses"][mask, z["labels"][mask], 0]
    orig = offsets(c, tr.delays(pos))
    models = {"fixed": (M, np.zeros(5), []), "shift": (M, orig, [])}
    for mode in ("clock", "array", "both"):
        models[mode] = estimate(c, pos, orig, mode)
    return models


def loc(pos, m, clock):
    return tr.delays(pos, m) + clock @ G.T


def summarize(z):
    from collections import defaultdict

    n = len(z["labels"])
    pred = defaultdict(lambda: np.zeros((n, 4)))
    settings = []
    for k in np.unique(z["groups"]):
        test = z["groups"] == k
        models = calibrate(z, ~test)
        settings.append(
            {
                key: {"clock": clk.tolist(), "mics": p.tolist(), "fit": history}
                for key, (p, clk, history) in models.items()
            }
        )
        for name, (m, clock, history) in models.items():
            pos = z["poses"][test, :, 0, :]
            d = loc(pos, m, clock)
            for band in ("wide", "partial", "voice", "upper", "all"):
                c = z[band][test]
                vals = tr.lookup(c, d)
                base = name + "_" + band
                pred[base][test] = vals.mean(2)
                pred[base + "_reverse"][test] = tr.lookup(c, -d).mean(2)
                pred[base + "_range"][test] = tr.lookup(c, d, 2).mean(2)
                if band == "wide":
                    for i in range(5):
                        pred[base + "_omit" + str(i)][test] = vals[:, :, (I != i) & (J != i)].mean(2)
    return {"settings": settings, "report": {k: tr.summaries(z, p) for k, p in pred.items()}}


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    with Run("0532 Fitting an array", ["calibrate"]).stage("calibrate"):
        with np.load(tr.OUT / "development.npz") as src:
            z = dict(src)
        payload = summarize(z)
        (HERE / "results.json").write_text(json.dumps(payload, allow_nan=False, indent=1) + "\n")
    return payload
