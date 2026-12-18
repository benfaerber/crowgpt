/**
 * The chart under the map: how recordists' pitch is spread in each region.
 *
 * It exists to show the overlap. A dot marks a region's average, a thick band
 * the middle half of its recordists and a thin line the middle four fifths,
 * all on one hertz scale, so the eye can see that the western rows sit lower
 * and that every row covers most of every other.
 */

import { ACCENTS, Region, VOICE_NAMES, Voice, grouped } from "./accents";
import { el } from "./dom";

const LOW = 500;
const HIGH = 820;
const TICKS = [500, 600, 700, 800];
const VOICES: Voice[] = ["west", "east", "coast"];

interface Targets {
  chart: Element | null;
  legend: Element | null;
  table: Element | null;
  toggle: Element | null;
}

function along(hz: number): string {
  return `${(((hz - LOW) / (HIGH - LOW)) * 100).toFixed(2)}%`;
}

export class RegionRanges {
  private readonly chart: HTMLElement | null;
  private readonly legend: HTMLElement | null;
  private readonly table: HTMLElement | null;
  private readonly toggle: HTMLButtonElement | null;

  constructor(targets: Targets) {
    this.chart = targets.chart as HTMLElement | null;
    this.legend = targets.legend as HTMLElement | null;
    this.table = targets.table as HTMLElement | null;
    this.toggle = targets.toggle as HTMLButtonElement | null;
  }

  render(): void {
    if (!this.chart) return;
    this.renderLegend();
    this.chart.replaceChildren(...ACCENTS.regions.map((region) => this.row(region)), this.axis());
    this.renderTable();
    this.wireToggle();
  }

  private renderLegend(): void {
    if (!this.legend) return;
    this.legend.replaceChildren(
      ...VOICES.map((voice) =>
        el(
          "span",
          { className: "legend-item" },
          el("span", { className: "legend-swatch", attrs: { "data-voice": voice } }),
          el("span", { className: "legend-label", text: VOICE_NAMES[voice] }),
        ),
      ),
    );
  }

  private row(region: Region): HTMLElement {
    const span = (className: string, from: number, to: number) => {
      const mark = el("span", { className });
      mark.style.left = along(from);
      mark.style.width = `calc(${along(to)} - ${along(from)})`;
      return mark;
    };
    const dot = el("span", { className: "range-dot" });
    dot.style.left = along(region.mean);
    const tip = el(
      "span",
      { className: "bar-tip", attrs: { "aria-hidden": "true" } },
      el("strong", { text: region.name }),
      el("span", { className: "bar-tip-value", text: `Average ${region.mean} Hz` }),
      el("span", { text: `Middle half ${region.p25} to ${region.p75} Hz` }),
      el("span", { text: `Middle four fifths ${region.p10} to ${region.p90} Hz` }),
      el("span", { text: `${grouped(region.people)} recordists` }),
    );
    const track = el(
      "span",
      { className: "range-track" },
      ...TICKS.map((hz) => {
        const line = el("span", { className: "range-grid" });
        line.style.left = along(hz);
        return line;
      }),
      span("range-whisker", region.p10, region.p90),
      span("range-band", region.p25, region.p75),
      dot,
    );
    return el(
      "div",
      {
        className: "range-row",
        attrs: {
          "data-voice": region.voice,
          tabindex: "0",
          role: "img",
          "aria-label":
            `${region.name}, ${VOICE_NAMES[region.voice]}: average ${region.mean} hertz, ` +
            `middle half ${region.p25} to ${region.p75}, ${grouped(region.people)} recordists`,
        },
      },
      el("span", { className: "range-name", text: region.name }),
      track,
      el("span", { className: "range-value", text: `${region.mean} Hz` }),
      tip,
    );
  }

  private axis(): HTMLElement {
    return el(
      "div",
      { className: "range-row range-axis", attrs: { "aria-hidden": "true" } },
      el("span", { className: "range-name" }),
      el(
        "span",
        { className: "range-track" },
        ...TICKS.map((hz) => {
          const tick = el("span", { className: "range-tick", text: `${hz}` });
          tick.style.left = along(hz);
          return tick;
        }),
      ),
      el("span", { className: "range-value", text: "Hz" }),
    );
  }

  private renderTable(): void {
    if (!this.table) return;
    const head = el("tr");
    for (const name of ["Region", "Voice", "Recordists", "Average", "Middle half", "Middle four fifths"]) {
      head.append(el("th", { text: name, attrs: { scope: "col" } }));
    }
    const body = el("tbody");
    for (const region of ACCENTS.regions) {
      body.append(
        el(
          "tr",
          {},
          el("th", { text: region.name, attrs: { scope: "row" } }),
          el("td", { text: VOICE_NAMES[region.voice] }),
          el("td", { text: grouped(region.people) }),
          el("td", { text: `${region.mean} Hz` }),
          el("td", { text: `${region.p25} to ${region.p75} Hz` }),
          el("td", { text: `${region.p10} to ${region.p90} Hz` }),
        ),
      );
    }
    this.table.replaceChildren(
      el(
        "table",
        {},
        el("caption", { text: "Pitch of recordists' calls by region, American Crow" }),
        el("thead", {}, head),
        body,
      ),
    );
  }

  private wireToggle(): void {
    if (!this.toggle || !this.table) return;
    this.toggle.addEventListener("click", () => {
      const showing = this.table!.hasAttribute("hidden");
      this.table!.toggleAttribute("hidden", !showing);
      this.toggle!.setAttribute("aria-expanded", String(showing));
      this.toggle!.textContent = showing ? "Hide table" : "Show as table";
    });
  }
}
