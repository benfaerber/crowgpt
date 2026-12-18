/**
 * The chart under the map: how recordists' pitch is spread in each place the
 * map names.
 *
 * It exists to show the overlap. A dot marks a place's average, a thick band
 * the middle half of its recordists and a thin line the middle four fifths,
 * all on one hertz scale, so the eye can see which places sit lower and that
 * every row covers most of every other.
 */

import { ACCENTS, Place, TONE_WORDS, Tone, grouped } from "./accents";
import { el } from "./dom";

const LOW = 500;
const HIGH = 820;
const TICKS = [500, 600, 700, 800];
const TONES: Tone[] = ["lower", "middle", "higher"];

interface Targets {
  chart: Element | null;
  legend: Element | null;
  table: Element | null;
  toggle: Element | null;
}

function along(hz: number): string {
  return `${(((hz - LOW) / (HIGH - LOW)) * 100).toFixed(2)}%`;
}

function capital(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export class PlaceRanges {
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
    this.chart.replaceChildren(...ACCENTS.places.map((place) => this.row(place)), this.axis());
    this.renderTable();
    this.wireToggle();
  }

  private renderLegend(): void {
    if (!this.legend) return;
    this.legend.replaceChildren(
      ...TONES.map((tone) =>
        el(
          "span",
          { className: "legend-item" },
          el("span", { className: "legend-swatch", attrs: { "data-tone": tone } }),
          el("span", { className: "legend-label", text: capital(TONE_WORDS[tone]) }),
        ),
      ),
    );
  }

  private row(place: Place): HTMLElement {
    const span = (className: string, from: number, to: number) => {
      const mark = el("span", { className });
      mark.style.left = along(from);
      mark.style.width = `calc(${along(to)} - ${along(from)})`;
      return mark;
    };
    const dot = el("span", { className: "range-dot" });
    dot.style.left = along(place.mean);
    const tip = el(
      "span",
      { className: "bar-tip", attrs: { "aria-hidden": "true" } },
      el("strong", { text: place.name }),
      el("span", { className: "bar-tip-value", text: `Average ${place.mean} Hz` }),
      el("span", { text: `Middle half ${place.p25} to ${place.p75} Hz` }),
      el("span", { text: `Middle four fifths ${place.p10} to ${place.p90} Hz` }),
      el("span", { text: `${grouped(place.people)} recordists` }),
    );
    const track = el(
      "span",
      { className: "range-track" },
      ...TICKS.map((hz) => {
        const line = el("span", { className: "range-grid" });
        line.style.left = along(hz);
        return line;
      }),
      span("range-whisker", place.p10, place.p90),
      span("range-band", place.p25, place.p75),
      dot,
    );
    return el(
      "div",
      {
        className: "range-row",
        attrs: {
          "data-tone": place.tone,
          tabindex: "0",
          role: "img",
          "aria-label":
            `${place.name}, ${TONE_WORDS[place.tone]}: average ${place.mean} hertz, ` +
            `middle half ${place.p25} to ${place.p75}, ${grouped(place.people)} recordists`,
        },
      },
      el("span", { className: "range-name", text: place.name }),
      track,
      el("span", { className: "range-value", text: `${place.mean} Hz` }),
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
    for (const name of ["Place", "Against the average", "Recordists", "Average", "Middle half", "Middle four fifths"]) {
      head.append(el("th", { text: name, attrs: { scope: "col" } }));
    }
    const body = el("tbody");
    for (const place of ACCENTS.places) {
      body.append(
        el(
          "tr",
          {},
          el("th", { text: place.name, attrs: { scope: "row" } }),
          el("td", { text: capital(TONE_WORDS[place.tone]) }),
          el("td", { text: grouped(place.people) }),
          el("td", { text: `${place.mean} Hz` }),
          el("td", { text: `${place.p25} to ${place.p75} Hz` }),
          el("td", { text: `${place.p10} to ${place.p90} Hz` }),
        ),
      );
    }
    this.table.replaceChildren(
      el(
        "table",
        {},
        el("caption", { text: "Pitch of recordists' calls by place, American Crow" }),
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
