"""Region names and other-corvid detections, shared by the audit scripts."""

import sqlite3
from collections import defaultdict

from rebuild import CORVIDS, DATA


def area(lat, lng):
    if (lat < 42 and lng < -120) or (lat < 36 and lng < -114.5):
        return "California"
    if lng < -121 and lat >= 42:
        return "Pacific Northwest"
    if lng < -102:
        return "Interior West"
    if lat < 37:
        return "South"
    return "Midwest" if lng < -83 else "Northeast"


def rivals():
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    found = defaultdict(set)
    for rid, species in db.execute("""select recording_id, d.species from detections d join recordings r
            on r.id=d.recording_id where r.slug='american-crow' and confidence>=0.1"""):
        if species in CORVIDS:
            found[rid].add(species)
    return found
