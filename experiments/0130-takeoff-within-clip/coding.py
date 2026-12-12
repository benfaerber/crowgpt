"""The two coders' answers for every sheet, and which events they verify.

Each coder writes batches of answers under `codes/` in the data folder, named
`a-*.json` and `b-*.json`. Run as a script this gathers them into the frozen
`labels.json` beside it, refusing if a sheet is missing an answer.

    python3 experiments/0130-takeoff-within-clip/coding.py
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0130-takeoff-within-clip"
LABELS = HERE / "labels.json"
SHEET_KEY = HERE / "sheet_key.json"
EVENTS = ("takeoff", "landing")
TIMES_AGREE_S = 1.0
HALF_STEP_S = 0.2


@dataclass
class Coded:
    """One sheet: what it was, and what each coder saw on it."""

    sheet: str
    key: str
    uploader: str
    kind: str
    t: float
    most_birds: int
    a: dict
    b: dict

    @property
    def answers(self) -> tuple[dict, dict]:
        return self.a, self.b

    @property
    def agreed(self) -> bool:
        return self.a["event"] == self.b["event"]

    @property
    def called_event(self) -> bool:
        return any(answer["event"] in (*EVENTS, "both") for answer in self.answers)

    @property
    def verified(self) -> str | None:
        """`takeoff` or `landing` when both coders saw the same lasting event
        at the same moment on a bird neither took for something else."""
        event = self.a["event"]
        if not self.agreed or event not in EVENTS:
            return None
        if not all(answer["sustained"] for answer in self.answers):
            return None
        if any(answer["corvid"] == "no" for answer in self.answers):
            return None
        times = [answer["event_t_s"] for answer in self.answers]
        if any(time is None for time in times) or abs(times[0] - times[1]) > TIMES_AGREE_S:
            return None
        return event

    @property
    def event_t(self) -> float:
        return (self.a["event_t_s"] + self.b["event_t_s"]) / 2 - HALF_STEP_S

    @property
    def one_bird(self) -> bool:
        return self.most_birds == 1 and all(answer["birds_in_view"] == "1" for answer in self.answers)


class Codings:
    def __init__(self, sheets: list[Coded]):
        self.sheets = sheets

    @classmethod
    def load(cls, folder: Path = HERE) -> "Codings":
        labels = json.loads((folder / LABELS.name).read_text())
        key = json.loads((folder / SHEET_KEY.name).read_text())
        return cls([Coded(**row, **labels[row["sheet"]]) for row in key])

    def verified(self, kind: str) -> list[Coded]:
        return [sheet for sheet in self.sheets if sheet.verified == kind]

    def of_kind(self, kind: str) -> list[Coded]:
        return [sheet for sheet in self.sheets if sheet.kind == kind]


def gather(out_dir: Path = OUT_DIR) -> dict:
    wanted = [row["sheet"] for row in json.loads((out_dir / "sheet_key.json").read_text())]
    labels = {sheet: {} for sheet in wanted}
    for coder in ("a", "b"):
        for batch in sorted((out_dir / "codes").glob(f"{coder}-*.json")):
            for answer in json.loads(batch.read_text()):
                labels[answer.pop("sheet")][coder] = answer
    missing = [sheet for sheet, answers in labels.items() if set(answers) != {"a", "b"}]
    if missing:
        raise SystemExit(f"{len(missing)} sheets lack an answer from a coder: {missing[:10]}")
    return labels


if __name__ == "__main__":
    LABELS.write_text(json.dumps(gather(), indent=1) + "\n")
    SHEET_KEY.write_text((OUT_DIR / "sheet_key.json").read_text())
    print(f"{len(json.loads(LABELS.read_text()))} sheets, two answers each -> {LABELS.name}")
