import { useState } from "react";

import { useDemoUsage } from "../api/client";
import type { DemoOutcome, DemoUsageDay, DemoUsageReport } from "../api/types";
import { formatTime } from "../format";
import { DayBars, daysSince, type DayBar } from "./DayBars";

/**
 * How the promo's "Ask it yourself" buttons are used.
 *
 * The same models as the chat above, asked by strangers on crowgpt.org. A
 * press is answered from a shelf of clips generated ahead, so most cost the
 * box a file read; the ones that waited, and the ones turned away, are how to
 * tell whether the shelf and the hourly allowance are the right size.
 *
 * No address is kept. A visitor is a mark that means something for one UTC
 * day, so a range shows visitor-days, not people.
 */

const RANGES = [7, 30, 90, 365] as const;

const OUTCOME_TEXT: Record<DemoOutcome, string> = {
  shelf: "answered at once",
  waited: "waited for a clip",
  rate_limited: "over the hourly allowance",
  busy: "box busy",
  unverified: "failed verification",
};

const REFUSALS: DemoOutcome[] = ["rate_limited", "busy", "unverified"];

class Usage {
  constructor(readonly days: DemoUsageDay[]) {}

  outcome(...names: DemoOutcome[]): number {
    return this.days.reduce(
      (sum, day) => sum + names.reduce((n, name) => n + (day.outcomes[name] ?? 0), 0),
      0,
    );
  }

  get answered(): number {
    return this.outcome("shelf", "waited");
  }

  get visitorDays(): number {
    return this.days.reduce((sum, day) => sum + day.visitors, 0);
  }

  item(key: string): number {
    return this.days.reduce((sum, day) => sum + (day.items[key] ?? 0), 0);
  }
}

function answeredOn(day: DemoUsageDay): number {
  return (day.outcomes.shelf ?? 0) + (day.outcomes.waited ?? 0);
}

/** A bar for every day in the range; days before counting began are not zeros. */
function pressBars(report: DemoUsageReport): DayBar[] {
  const byDay = new Map(report.days.map((day) => [day.day, day]));
  const began = report.since?.slice(0, 10);
  const today = new Date().toISOString().slice(0, 10);
  return daysSince(report.first).map((day) => {
    if (!began || day < began) return { day, value: 0, detail: "not counted yet", missing: true };
    const row = byDay.get(day);
    const answered = row ? answeredOn(row) : 0;
    const refused = row ? REFUSALS.reduce((n, name) => n + (row.outcomes[name] ?? 0), 0) : 0;
    return {
      day,
      value: answered,
      detail:
        `${answered} answered, ${row?.visitors ?? 0} visitors` +
        (refused ? `, ${refused} turned away` : "") +
        (day === today ? " (so far)" : ""),
      provisional: day === today,
    };
  });
}

export function DemoUsagePanel({ signedIn }: { signedIn: boolean }) {
  const [days, setDays] = useState<number>(30);
  const report = useDemoUsage(signedIn, days);

  if (report.isPending) return <div className="card muted">Loading…</div>;
  if (report.error) {
    return <div className="card note">Could not load the promo&apos;s usage — {report.error.message}</div>;
  }

  const data = report.data!;
  const usage = new Usage(data.days);
  const most = Math.max(1, ...data.items.map((item) => usage.item(item.key)));

  return (
    <div className="card usage">
      <div className="traffic-head">
        <h2>Asked on crowgpt.org</h2>
        <div className="traffic-ranges" role="group" aria-label="Range">
          {RANGES.map((n) => (
            <button key={n} className={n === days ? "" : "ghost"} onClick={() => setDays(n)}>
              {n === 365 ? "Year" : `${n} days`}
            </button>
          ))}
        </div>
      </div>
      <div className="note">
        {data.since
          ? `Presses of the promo's "Ask it yourself" buttons, counted since ${formatTime(data.since)}. `
          : "Nobody has pressed one of the promo's \"Ask it yourself\" buttons since counting began. "}
        UTC days. No address is kept, so visitors are counted per day and a range shows
        visitor-days. Your own presses are counted.
      </div>
      <div className="tiles">
        <Tile label="Calls answered" value={usage.answered} />
        <Tile label="Visitor-days" value={usage.visitorDays} />
        <Tile label="Answered at once" value={usage.outcome("shelf")} />
        <Tile label="Waited for a clip" value={usage.outcome("waited")} />
        <Tile label="Turned away" value={usage.outcome(...REFUSALS)} />
      </div>
      <DayBars title="Calls answered per day" bars={pressBars(data)} />

      <div className="usage-grid">
        <section>
          <h3>What was asked for</h3>
          <div className="bars">
            {data.items.map((item) => {
              const asked = usage.item(item.key);
              const waiting = data.shelf[item.key] ?? 0;
              return (
                <div className="bar" key={item.key}>
                  <div className="name">
                    {item.label}
                    <span
                      className={waiting === 0 ? "usage-shelf bare" : "usage-shelf"}
                      title="Finished clips waiting on the shelf right now"
                    >
                      {" "}· {waiting} of {data.depth} ready
                    </span>
                  </div>
                  <div className="track">
                    <div className="fill" style={{ width: `${(asked / most) * 100}%` }} />
                  </div>
                  <div className="v">{asked.toLocaleString()}</div>
                </div>
              );
            })}
          </div>
        </section>
        <section>
          <h3>Turned away</h3>
          <table>
            <tbody>
              {REFUSALS.map((name) => (
                <tr key={name}>
                  <td>{OUTCOME_TEXT[name]}</td>
                  <td className="num">{usage.outcome(name).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="muted usage-foot">
            An address gets {data.presses_per_hour} presses an hour.
          </div>
        </section>
      </div>

      <h3>Latest presses</h3>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>When</th>
              <th>Asked for</th>
              <th>What happened</th>
              <th title="The same mark is the same visitor, within one UTC day only">Visitor</th>
            </tr>
          </thead>
          <tbody>
            {data.recent.length === 0 ? (
              <tr>
                <td colSpan={4} className="muted">No presses yet.</td>
              </tr>
            ) : null}
            {data.recent.map((press, index) => (
              <tr key={`${press.created_at}-${index}`}>
                <td className="muted">{formatTime(press.created_at)}</td>
                <td>{data.items.find((item) => item.key === press.item)?.label ?? press.item}</td>
                <td className={REFUSALS.includes(press.outcome) ? "usage-refused" : undefined}>
                  {OUTCOME_TEXT[press.outcome] ?? press.outcome}
                </td>
                <td className="muted usage-mark">{press.visitor ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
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
