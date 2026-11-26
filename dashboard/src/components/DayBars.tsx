import { useState } from "react";

/** One UTC day on the chart. */
export interface DayBar {
  day: string;
  value: number;
  /** What hovering the day says after its date. */
  detail: string;
  /** Nothing was counted that day, which is not the same as a count of zero. */
  missing?: boolean;
  /** The day is not over, so the bar is still growing. */
  provisional?: boolean;
}

/** Every UTC day from `first` to today, as the keys a row is stored under. */
export function daysSince(first: string): string[] {
  const out: string[] = [];
  const today = new Date().toISOString().slice(0, 10);
  for (let at = new Date(`${first}T00:00:00Z`); ; at.setUTCDate(at.getUTCDate() + 1)) {
    const key = at.toISOString().slice(0, 10);
    out.push(key);
    if (key >= today) break;
  }
  return out;
}

/**
 * A count per day as bars, the day under the pointer read out in the title.
 * The Traffic page's chart, shared so every per-day count on the dashboard
 * is the same picture.
 */
export function DayBars({ title, bars }: { title: string; bars: DayBar[] }) {
  const [hover, setHover] = useState<number | null>(null);
  const height = 160;
  const width = 900;
  const slot = width / Math.max(bars.length, 1);
  const peak = Math.max(1, ...bars.map((d) => (d.missing ? 0 : d.value)));
  const scale = (n: number) => (n / peak) * (height - 24);
  const barWidth = Math.max(1, slot - 2);
  const shown = hover === null ? null : bars[hover];

  return (
    <div className="traffic-chart">
      <div className="traffic-chart-title">
        {title}
        <span className="muted">
          {shown ? ` · ${shown.day}: ${shown.detail}` : ` · peak ${peak}`}
        </span>
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" role="img"
        aria-label={title} onMouseLeave={() => setHover(null)}>
        <line x1="0" x2={width} y1={height - 1} y2={height - 1} className="traffic-axis" />
        {bars.map((d, i) => {
          const x = i * slot + (slot - barWidth) / 2;
          return (
            <g key={d.day} onMouseEnter={() => setHover(i)}>
              <rect x={i * slot} y="0" width={slot} height={height} fill="transparent" />
              {d.missing ? (
                <rect x={x} y={height - 3} width={barWidth} height="2" className="traffic-missing" />
              ) : (
                <path d={outline(x, height - 1, barWidth, scale(d.value))}
                  className={`traffic-bar${d.provisional ? " provisional" : ""}${hover === i ? " hot" : ""}`} />
              )}
            </g>
          );
        })}
      </svg>
      <div className="traffic-axis-labels muted">
        <span>{bars[0]?.day}</span>
        <span>{bars[bars.length - 1]?.day}</span>
      </div>
    </div>
  );
}

/** A bar anchored to the baseline with its data end rounded. */
function outline(x: number, base: number, w: number, h: number): string {
  if (h <= 0) return "";
  const r = Math.min(4, w / 2, h);
  return `M${x},${base} V${base - h + r} Q${x},${base - h} ${x + r},${base - h} H${x + w - r} Q${x + w},${base - h} ${x + w},${base - h + r} V${base} Z`;
}
