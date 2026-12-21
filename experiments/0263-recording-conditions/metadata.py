"""Recover short recording codes and compare two independent date fields."""

import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0256-independent-sequences"))
from subjects import by, load_csv, save, trains

__all__ = ["HERE", "by", "codes", "date_key", "save", "trains"]


def parse(name):
    key = name.lower().strip()
    m = re.search(r"20[01]\d[01]\d[0-3]\d", key)
    date = None
    if m:
        try:
            date = datetime.strptime(m.group(), "%Y%m%d").date().toordinal()
        except ValueError:
            pass
    code = re.sub(r"[\W\d_]+", "", key)
    group = next(
        (
            prefix
            for prefix in ("hl", "hr", "vl", "vr")
            if code.startswith("p" + prefix)
        ),
        None,
    )
    suffix = code[len(group) + 1 :] if group is not None else ""
    return date, group, suffix


def codes():
    g = load_csv("sequences.csv")
    z = {}
    for i, (name, v) in enumerate(sorted(by(g, "filename").items())):
        if v[0]["Population"].lower() != "spain":
            continue
        file_day, location, code = parse(name)
        day_set = {
            datetime.strptime(r["date"], "%d.%m.%y").date().toordinal() for r in v
        }
        ok = len(day_set) == 1
        day = next(iter(day_set)) if ok else None
        z[i] = {
            "day": day,
            "embedded": file_day,
            "location": location,
            "code": code,
            "status": "ambiguous"
            if not ok
            else "absent"
            if file_day is None
            else "agreement"
            if file_day == day
            else "disagreement",
            "n": len(v),
        }
    return z


def date_key(d, mode):
    if mode == "day":
        return d["day"]
    if mode == "clean":
        return d["day"] if d["status"] == "agreement" else None
    if mode == "embedded":
        return d["embedded"]
    raise ValueError(mode)
