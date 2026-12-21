"""Local level and channel checks for the four entries before a projected beat."""

import json

import numpy as np
from display import HERE, KEY, ROWS, spec, stereo
from scipy.ndimage import uniform_filter1d
from timing import marked


def balance(p, t):
    energy = p[t : t + 20].sum((0, 2))
    return round(float(10 * np.log10(energy[0] / energy[1])), 2)


def audit(row):
    a = row["a"]
    b = row["b"]
    k = row["name"]
    p = abs(spec(stereo(ROWS[KEY[k]]))) ** 2
    level = 10 * np.log10(
        np.maximum(uniform_filter1d(p.sum((1, 2)).astype(float), 5), 1e-12)
    )
    last = a[-1]
    gap = row["gap"]
    later = {"12": 350, "14": 381, "29": 280, "61": 351}[k]
    out = {
        "a_balance_db": [balance(p, i) for i in a],
        "b_balance_db": [balance(p, i) for i in [b, later]],
        "entry_relative_to_next_ms": 10 * (b - (2 * last - a[-2])),
    }
    if gap < 0:
        # Dominant channel changes within the combined sound. Compare each
        # solo portion and check the absence of a power trough in between.
        out.update(
            last_tail_balance_db=balance(p, last + 7),
            trough_relative_db=round(
                float(level[b + 10 : last + 15].min() - level.max()), 1
            ),
        )
    else:
        valley = row["end"] + 3 + level[row["end"] + 3 : b - 2].argmin()
        dip = level[valley]
        top_a = level[last : row["end"]].max()
        top_b = level[b : b + 35].max()
        out.update(dip_below_quieter_peak_db=round(float(min(top_a, top_b) - dip), 1))
        # Use a local half-height threshold in dB between trough and peak.
        t_a = last + np.where(level[last:valley] > (dip + top_a) / 2)[0][-1] + 1
        t_b = valley + np.where(level[valley : b + 35] > (dip + top_b) / 2)[0][0]
        out.update(
            local_gap_ms=int((t_b - t_a) * 10),
            local_vs_beat_ms=int((t_b - (2 * last - a[-2])) * 10),
        )
    return out


if __name__ == "__main__":
    out = {
        r["name"]: audit(r) for r in marked() if r["name"] in ["12", "14", "29", "61"]
    }
    (HERE / "audit.json").write_text(json.dumps(out, indent=2) + "\n")
    print(out)
