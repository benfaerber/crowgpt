import { useState } from "react";

import { useTraffic } from "../api/client";
import type { TrafficDay, TrafficSummary } from "../api/types";
import { formatTime } from "../format";
import { DayBars, daysSince, type DayBar } from "./DayBars";

/**
 * crowgpt.org's visitors, a day at a time.
 *
 * Views and visitors count only browsers that ran the page's JavaScript (the
 * Cloudflare beacon), so scanners faking a browser are not in them. Visitors
 * are distinct IPs within one day; the IPs are not kept, so a range shows
 * visitor-days, not people. Ben's own visits are in every number.
 */

const RANGES = [7, 30, 90, 365] as const;
const STALE_AFTER_MS = 3 * 3600 * 1000;

type Tally = Record<string, number>;

class Range {
  constructor(readonly days: TrafficDay[]) {}

  total(pick: (s: TrafficSummary) => number): number {
    return this.days.reduce((sum, d) => sum + pick(d.summary), 0);
  }

  kind(name: string): number {
    return this.total((s) => s.kinds[name] ?? 0);
  }

  merged(pick: (s: TrafficSummary) => Tally): [string, number][] {
    const out: Tally = {};
    for (const d of this.days) {
      for (const [key, n] of Object.entries(pick(d.summary) ?? {})) out[key] = (out[key] ?? 0) + n;
    }
    return Object.entries(out).sort((a, b) => b[1] - a[1]);
  }
}

/** Every UTC day from `first` to today as a bar, with or without a row. */
function viewBars(first: string, days: TrafficDay[]): DayBar[] {
  const byDay = new Map(days.map((d) => [d.day, d]));
  return daysSince(first).map((day) => {
    const row = byDay.get(day);
    if (!row) return { day, value: 0, detail: "not collected", missing: true };
    const { views, visitors } = row.summary;
    return {
      day,
      value: views,
      detail: `${views} views, ${visitors} visitors${row.final ? "" : " (so far)"}`,
      provisional: !row.final,
    };
  });
}

export function TrafficPage({ signedIn }: { signedIn: boolean }) {
  const [days, setDays] = useState<number>(30);
  const report = useTraffic(signedIn, days);

  if (report.isPending) return <div className="card muted">Loading…</div>;
  if (report.error) return <div className="card note">Could not load traffic — {report.error.message}</div>;

  const data = report.data!;
  const range = new Range(data.days);
  const stale = !data.last_fetched || Date.now() - Date.parse(data.last_fetched) > STALE_AFTER_MS;

  return (
    <>
      <div className="card">
        <div className="traffic-head">
          <h2>crowgpt.org traffic</h2>
          <div className="traffic-ranges" role="group" aria-label="Range">
            {RANGES.map((n) => (
              <button key={n} className={n === days ? "" : "ghost"} onClick={() => setDays(n)}>
                {n === 365 ? "Year" : `${n} days`}
              </button>
            ))}
          </div>
        </div>
        <div className={stale ? "note traffic-warn" : "note"}>
          {data.last_fetched
            ? `Last pulled from Cloudflare ${formatTime(data.last_fetched)}. `
            : "The traffic worker has not written anything yet. "}
          {stale ? "The traffic worker writes hourly, so this is behind: check its log. " : ""}
          UTC days. Your own visits are counted.
        </div>
        <div className="tiles">
          <Tile label="Page views" value={range.total((s) => s.views)} />
          <Tile label="Visitor-days" value={range.total((s) => s.visitors)} />
          <Tile label="AI assistant fetches" value={range.kind("assistant")} />
          <Tile label="Link previews" value={range.kind("preview")} />
          <Tile label="Search crawls" value={range.kind("search")} />
          <Tile label="AI crawls" value={range.kind("ai crawler")} />
          <Tile label="Probes" value={range.kind("probe")} />
        </div>
        <DayBars title="Page views per day" bars={viewBars(data.first, data.days)} />
      </div>

      <div className="traffic-grid">
        <Ranked title="Visitors by country" note="Distinct IPs per day, summed over the range."
          rows={range.merged((s) => s.countries)} unit="visitor-days" />
        <Ranked title="Pages opened" note="By anything browser-shaped, scanners included; views above count only real browsers."
          rows={range.merged((s) => s.pages)} unit="loads" />
        <Ranked title="AI assistants" note="An assistant fetching a page for a person, by the name it claims."
          rows={range.merged((s) => s.agents.assistant)} unit="fetches" />
        <Ranked title="Link previews" note="Usually a link being shared."
          rows={range.merged((s) => s.agents.preview)} unit="fetches" />
        <Ranked title="Search and AI crawlers"
          rows={[...range.merged((s) => s.agents.search), ...range.merged((s) => s.agents["ai crawler"])]
            .sort((a, b) => b[1] - a[1])} unit="requests" />
        <Ranked title="Probes" note="Requests hunting for secrets or refused, including scanners using AI names."
          rows={range.merged((s) => s.probes)} unit="requests" />
      </div>
    </>
  );
}

function Tile({ label, value }: { label: string; value: number }) {
  return (
    <div className="tile">
      <div className="n">{value.toLocaleString()}</div>
      <div className="k">{label}</div>
    </div>
  );
}

function Ranked({ title, note, rows, unit }: { title: string; note?: string; rows: [string, number][]; unit: string }) {
  return (
    <div className="card">
      <h2>{title}</h2>
      {note ? <div className="note">{note}</div> : null}
      <table className="traffic-table">
        <tbody>
          {rows.length === 0 ? (
            <tr><td className="muted">None in this range.</td></tr>
          ) : rows.slice(0, 12).map(([key, n]) => (
            <tr key={key}>
              <td className="traffic-key" title={key}>{key}</td>
              <td className="num" title={`${n} ${unit}`}>{n.toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
