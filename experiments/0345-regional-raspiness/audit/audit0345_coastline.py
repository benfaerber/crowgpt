"""Claim 4: does the coast get rougher going north, and where does it stop going inland?"""

import json

import numpy as np
from audit0345_data import ARCHIVES, HERE, AuditRows, by_archive, show

NORTH = 42
COLUMBIA = 46.2
INLAND_STATES = ("Washington", "Oregon", "British Columbia", "Idaho", "Montana", "Alberta")


class Coastline:
    def __init__(self):
        self.rows = AuditRows()
        self.values = self.rows.harmonic

    def _people(self, keep):
        """One row per person: their average measure, latitude and longitude among the kept recordings."""
        r = self.rows
        people, who = np.unique(r.person[keep], return_inverse=True)
        count = np.bincount(who)
        return (
            np.bincount(who, self.values[keep]) / count,
            np.bincount(who, r.lat[keep]) / count,
            np.bincount(who, r.lng[keep]) / count,
        )

    def slope_on_latitude(self, keep, draws=2000):
        """Decibels per degree of latitude across people, people drawn again."""
        out = {}
        for archive in ARCHIVES + ("both",):
            use = keep if archive == "both" else keep & (self.rows.archive == archive)
            y, lat, _ = self._people(use)
            if len(y) < 20:
                out[archive] = {"people": int(len(y)), "slope": None}
                continue
            rng = np.random.default_rng(3)
            pick = rng.integers(0, len(y), (draws, len(y)))
            slopes = [np.polyfit(lat[p], y[p], 1)[0] for p in pick]
            low, high = np.percentile(slopes, [2.5, 97.5])
            out[archive] = {
                "people": int(len(y)),
                "slope": round(float(np.polyfit(lat, y, 1)[0]), 3),
                "low": round(float(low), 3),
                "high": round(float(high), 3),
            }
        return out

    def bands_of_latitude(self):
        r = self.rows
        west_edge = r.coast | (r.region == "California")
        edges = [(32, 36), (36, 39), (39, 42), (42, 44), (44, 46.2), (46.2, 48), (48, 49), (49, 52), (52, 72)]
        return {
            f"{a} to {b} N": by_archive(r, self.values, west_edge & (r.lat >= a) & (r.lat < b), r.east)
            for a, b in edges
        }

    def bands_of_longitude(self):
        r = self.rows
        north = (r.lat >= NORTH) & (r.lat < 55) & (r.lng < -102)
        edges = [(-135, -123), (-123, -122), (-122, -121), (-121, -119), (-119, -116), (-116, -102)]
        return {
            f"{abs(a)} to {abs(b)} W": by_archive(r, self.values, north & (r.lng >= a) & (r.lng < b), r.east)
            for a, b in edges
        }

    def outside_every_outline(self):
        """Coast recordings whose point falls in no state or province, which a table by state leaves out."""
        r = self.rows
        loose = r.coast & (r.state == "")
        return {
            "recordings": int(loose.sum()),
            "of_coast_recordings": int(r.coast.sum()),
            "people": len(set(r.person[loose])),
            "of_coast_people": len(set(r.person[r.coast])),
            "north_of_55": int((loose & (r.lat >= 55)).sum()),
            "against_the_east": by_archive(r, self.values, loose, r.east),
        }

    def report(self):
        r = self.rows
        south_of_columbia, north_of_columbia = r.coast & (r.lat < COLUMBIA), r.coast & (r.lat >= COLUMBIA)
        inland = (r.region == "Interior West") & (r.lat >= NORTH) & np.isin(r.state, INLAND_STATES)
        return {
            "slope_db_per_degree_north": {
                "whole coast, Oregon to Alaska": self.slope_on_latitude(r.coast),
                "California to Alaska": self.slope_on_latitude(r.coast | (r.region == "California")),
                "Washington, British Columbia and Alaska only": self.slope_on_latitude(north_of_columbia),
                "Oregon only": self.slope_on_latitude(south_of_columbia),
            },
            "against_the_east_by_latitude": self.bands_of_latitude(),
            "against_the_east_by_longitude_north_of_42": self.bands_of_longitude(),
            "coast_people_in_no_state_outline": self.outside_every_outline(),
            "north_of_the_columbia_against_oregon_coast_side": by_archive(
                r, self.values, north_of_columbia, south_of_columbia
            ),
            "oregon_coast_side_against_california": by_archive(
                r, self.values, south_of_columbia, r.region == "California"
            ),
            "coast_against_inland_at_the_same_latitudes": by_archive(r, self.values, r.coast, inland),
            "inland_against_east": by_archive(r, self.values, inland, r.east),
        }


def main():
    found = Coastline().report()
    (HERE / "audit0345_coastline.json").write_text(json.dumps(found, indent=1) + "\n")
    print("## slope")
    for name, slopes in found["slope_db_per_degree_north"].items():
        print(" ", name, json.dumps(slopes))
    for section in ("against_the_east_by_latitude", "against_the_east_by_longitude_north_of_42"):
        print("##", section)
        for name, gap in found[section].items():
            show(name, gap)
    loose = found.pop("coast_people_in_no_state_outline")
    print("## in no state outline", {k: v for k, v in loose.items() if k != "against_the_east"})
    show("in no state outline against the East", loose["against_the_east"])
    for name in list(found)[3:]:
        show(name, found[name])


if __name__ == "__main__":
    main()
