"""What the two coders saw on the fresh sheets: how often the finder was
right, and what 0130's comparison says about the events that verified.

Run with `gather` first to freeze the coders' answers beside this file.

    data/venvs/video-index/bin/python experiments/0131-takeoff-finder/validate.py gather
    data/venvs/video-index/bin/python experiments/0131-takeoff-finder/validate.py
"""

from __future__ import annotations

import json
import sys

import numpy as np

from finder import HERE, OUT_DIR, REPO
from scan import Scan

sys.path.insert(0, str(REPO / "experiments" / "0130-takeoff-within-clip"))
from coding import Coded, Codings, gather  # noqa: E402
from paired import Evidence, Report  # noqa: E402

LABELS = HERE / "labels.json"
SHEET_KEY = HERE / "sheet_key.json"


class FreshSheets:
    def __init__(self):
        labels = json.loads(LABELS.read_text())
        rows = json.loads(SHEET_KEY.read_text())
        self.group = {row["sheet"]: row.pop("group") for row in rows}
        self.sheets = [Coded(**row, **labels[row["sheet"]]) for row in rows]

    def of(self, group: str, kind: str | None = None) -> list[Coded]:
        return [sheet for sheet in self.sheets
                if self.group[sheet.sheet] == group and kind in (None, sheet.kind)]

    @staticmethod
    def tally(sheets: list[Coded], kind: str) -> dict:
        right = [sheet for sheet in sheets if sheet.verified == kind]
        return {"sheets": len(sheets),
                "uploaders": len({sheet.uploader for sheet in sheets}),
                "verified_as_proposed": len(right),
                "verified_uploaders": len({sheet.uploader for sheet in right}),
                "verified_as_the_other_kind": sum(sheet.verified not in (None, kind) for sheet in sheets),
                "either_coder_saw_an_event": sum(sheet.called_event for sheet in sheets),
                "both_coders_saw_nothing": sum(all(a["event"] == "neither" for a in sheet.answers) for sheet in sheets)}

    def checked(self) -> dict:
        table = {f"{group} {kind}": self.tally(self.of(group, kind), kind)
                 for group in ("sample", "heard") for kind in ("takeoff", "landing")}
        decoys = self.of("decoy")
        table["decoy"] = {"sheets": len(decoys),
                          "either_coder_saw_an_event": sum(sheet.called_event for sheet in decoys),
                          "verified_event": sum(sheet.verified is not None for sheet in decoys)}
        table["coders_agree_on_event"] = float(np.mean([sheet.agreed for sheet in self.sheets]))
        return table

    def verdict(self) -> str:
        sample = self.tally(self.of("sample", "takeoff"), "takeoff")
        decoys = self.of("decoy")
        share = sample["verified_as_proposed"] / sample["sheets"]
        quiet = sum(sheet.called_event for sheet in decoys) <= len(decoys) / 10
        if share >= 0.5 and quiet:
            return "works"
        return "partly" if share >= 0.25 else "failed"


def main():
    if sys.argv[1:] == ["gather"]:
        LABELS.write_text(json.dumps(gather(OUT_DIR), indent=1) + "\n")
        SHEET_KEY.write_text((OUT_DIR / "sheet_key.json").read_text())
        print(f"{len(json.loads(LABELS.read_text()))} sheets, two answers each -> {LABELS.name}")
        return
    fresh = FreshSheets()
    report = Report(Codings(fresh.sheets), Evidence(Scan.load().clips))
    results = {"finder": fresh.verdict(), "sheets": fresh.checked(),
               "loudness_slope_ms_per_db": report.evidence.slopes["fwhm_s"] * 1000,
               "control_clips_with_caws": len(report.evidence.controls),
               "takeoff_caw_width": report.three_tests("takeoff", "less"),
               "landing_caw_width": report.three_tests("landing", "greater"),
               "takeoff_other_measures": report.other_measures()}
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
