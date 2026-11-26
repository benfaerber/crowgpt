"""How the promo's CrowGPT buttons are used — one row per press, kept.

`stores/demo.py` answers a press and forgets it a day later. This is the
record that stays: when, which item, and what became of it. Revision 0046
says why it holds a per-day visitor mark rather than an address.
"""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from .db_base import Database

#: Answered at once with a finished clip off the shelf.
SHELF = "shelf"
#: Handed a job still generating, and the page polled for it.
WAITED = "waited"
#: Turned away: over the hourly allowance, the box busy, or verification failed.
RATE_LIMITED = "rate_limited"
BUSY = "busy"
UNVERIFIED = "unverified"

ANSWERED = (SHELF, WAITED)
REFUSED = (RATE_LIMITED, BUSY, UNVERIFIED)

#: Refusals written per UTC day. An answered press is bounded by the hourly
#: allowance and a Turnstile token; a refused one costs its sender nothing, so
#: without a ceiling a loop of them is a way to grow this table.
REFUSALS_KEPT_PER_DAY = 5000

#: How many of the latest presses a report lists one by one.
RECENT = 40


class DemoUsage(Database):
    def record(self, item, outcome, address=None, generation_id=None, now=None) -> None:
        now = now or datetime.now(timezone.utc)
        day = now.date().isoformat()
        with self._connect() as conn:
            if outcome in REFUSED and conn.execute(
                    f"SELECT COUNT(*) FROM demo_presses WHERE day = ? AND outcome IN "
                    f"({','.join('?' * len(REFUSED))})", (day, *REFUSED)
            ).fetchone()[0] >= REFUSALS_KEPT_PER_DAY:
                return
            conn.execute(
                "INSERT INTO demo_presses (created_at, day, item, outcome, visitor, generation_id) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (now.isoformat(), day, item, outcome,
                 self._mark(conn, day, address) if address else None, generation_id))

    @staticmethod
    def _mark(conn, day, address) -> str:
        """The address keyed with the day's salt. Ending a day is deleting its
        salt, after which no mark of that day can be recomputed from anything."""
        conn.execute("DELETE FROM demo_press_salts WHERE day < ?", (day,))
        conn.execute("INSERT OR IGNORE INTO demo_press_salts (day, salt) VALUES (?, ?)",
                     (day, secrets.token_hex(16)))
        salt = conn.execute("SELECT salt FROM demo_press_salts WHERE day = ?", (day,)).fetchone()[0]
        return hmac.new(bytes.fromhex(salt), address.encode(), hashlib.sha256).hexdigest()[:12]

    def report(self, days=30, now=None) -> dict:
        """Each UTC day with a press in the last `days`, today included; the
        latest presses one by one; and when counting began."""
        today = (now or datetime.now(timezone.utc)).date()
        first = (today - timedelta(days=days - 1)).isoformat()
        with self._connect() as conn:
            tallies = conn.execute(
                "SELECT day, item, outcome, COUNT(*) AS presses FROM demo_presses "
                "WHERE day >= ? GROUP BY day, item, outcome", (first,)).fetchall()
            visitors = dict(conn.execute(
                "SELECT day, COUNT(DISTINCT visitor) FROM demo_presses "
                "WHERE day >= ? GROUP BY day", (first,)).fetchall())
            recent = [dict(row) for row in conn.execute(
                "SELECT created_at, item, outcome, visitor FROM demo_presses "
                "ORDER BY id DESC LIMIT ?", (RECENT,))]
            since = conn.execute("SELECT MIN(created_at) FROM demo_presses").fetchone()[0]
        by_day = {}
        for row in tallies:
            entry = by_day.setdefault(row["day"], {
                "day": row["day"], "items": {}, "outcomes": {}, "visitors": visitors[row["day"]]})
            if row["outcome"] in ANSWERED:
                entry["items"][row["item"]] = entry["items"].get(row["item"], 0) + row["presses"]
            entry["outcomes"][row["outcome"]] = entry["outcomes"].get(row["outcome"], 0) + row["presses"]
        return {"first": first, "since": since, "recent": recent,
                "days": [by_day[day] for day in sorted(by_day)]}
