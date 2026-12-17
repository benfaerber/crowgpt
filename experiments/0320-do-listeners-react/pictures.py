"""Spectrograms of chosen calls with the found onset marked, to check by eye
that the sound is a crow's and the time is right.

    crowgpt/.venv/bin/python experiments/0320-do-listeners-react/pictures.py <moment ids file> <output.png>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from paths import load, manifest
from sounds import RATE, decode


def main():
    wanted = json.loads(Path(sys.argv[1]).read_text())
    moments, clips = {m["id"]: m for m in load("moments.json")}, manifest()
    heard = load("calls.json")
    figure, axes = plt.subplots(6, 5, figsize=(20, 17))
    for axis, (number, name) in zip(axes.ravel(), enumerate(wanted, 1)):
        call = moments[name]["call"]
        audio = decode(clips[moments[name]["clip"]]["audio"])
        piece = audio[int((call["onset"] - 2) * RATE):int((call["onset"] + 2) * RATE)]
        axis.specgram(piece, NFFT=1024, noverlap=768, Fs=RATE, cmap="magma", vmin=-130)
        axis.set_ylim(0, 8000)
        axis.axvline(1.97, color="cyan", lw=0.7)
        axis.set_title(f"{number}  rise {call['rise_db']:.0f} dB  alone {heard[name]['corvid_alone']:.2f}", fontsize=9)
        axis.set_xticks([])
    plt.tight_layout()
    plt.savefig(sys.argv[2], dpi=70)


if __name__ == "__main__":
    main()
