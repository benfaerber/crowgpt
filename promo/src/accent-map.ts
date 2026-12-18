/**
 * The map on the Accents page: how high crows caw, hexagon by hexagon.
 *
 * Pitch is a polarity, lower or higher than the continent's average, so the
 * colour runs from one hue through a neutral middle to the other and stops
 * growing at FULL semitones either way. The page's two series colours are the
 * poles, which keeps the western voice the same colour here and in the chart
 * below it.
 *
 * Everything a hexagon says on hover it also says to a keyboard (tab to the
 * map, then the arrow keys) and in the table behind the toggle.
 */

import { ACCENTS, Hexagon, VOICE_NAMES, Voice, grouped } from "./accents";
import { el } from "./dom";

const SVG = "http://www.w3.org/2000/svg";
const FULL = 1.2;
const GAP_KM = 7;
const START = "Utah";

const LABELS: { voice: Voice; text: string; x: number; y: number }[] = [
  { voice: "west", text: VOICE_NAMES.west, x: -2450, y: 540 },
  { voice: "east", text: VOICE_NAMES.east, x: 2440, y: 470 },
  { voice: "coast", text: "Northwest coast", x: -2640, y: -1960 },
];

const MOVES: Record<string, [number, number]> = {
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
};

interface Targets {
  map: Element | null;
  scale: Element | null;
  table: Element | null;
  toggle: Element | null;
}

function shape(tag: string, attrs: Record<string, string>): SVGElement {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

function hertz(shift: number): number {
  return Math.round(ACCENTS.average * 2 ** (shift / 12));
}

function colour(shift: number): string {
  const share = Math.min(1, Math.abs(shift) / FULL) * 100;
  const pole = shift < 0 ? "--accent-low" : "--accent-high";
  return `color-mix(in oklab, var(${pole}) ${share.toFixed(0)}%, var(--accent-mid))`;
}

export class AccentMap {
  private readonly map: HTMLElement | null;
  private readonly scale: HTMLElement | null;
  private readonly table: HTMLElement | null;
  private readonly toggle: HTMLButtonElement | null;
  private readonly hexagons = ACCENTS.hexagons;
  private readonly cells: SVGElement[] = [];
  private readonly tip = el("div", { className: "accent-tip", attrs: { role: "status" } });
  private readonly ring = shape("polygon", { class: "accent-ring" });
  private active = Math.max(0, this.hexagons.findIndex((h) => h.place.startsWith(START)));

  constructor(targets: Targets) {
    this.map = targets.map as HTMLElement | null;
    this.scale = targets.scale as HTMLElement | null;
    this.table = targets.table as HTMLElement | null;
    this.toggle = targets.toggle as HTMLButtonElement | null;
  }

  render(): void {
    if (!this.map) return;
    this.renderScale();
    this.renderMap();
    this.renderTable();
    this.wireToggle();
  }

  private renderScale(): void {
    if (!this.scale) return;
    const tick = (text: string, modifier = "") =>
      el("span", { className: `accent-scale-tick ${modifier}`.trim(), text });
    this.scale.replaceChildren(
      el("span", { className: "accent-scale-bar" }),
      el(
        "span",
        { className: "accent-scale-ticks" },
        tick(`${hertz(-FULL)} Hz or lower`),
        tick(`${ACCENTS.average} Hz, the average`, "accent-scale-tick-mid"),
        tick(`${hertz(FULL)} Hz or higher`, "accent-scale-tick-end"),
      ),
    );
  }

  private renderMap(): void {
    const [left, top, right, bottom] = ACCENTS.box;
    const svg = shape("svg", {
      viewBox: `${left} ${top} ${right - left} ${bottom - top}`,
      class: "accent-svg",
      "aria-hidden": "true",
    });
    svg.append(
      shape("path", { class: "accent-land accent-land-far", d: ACCENTS.neighbours }),
      shape("path", { class: "accent-land", d: ACCENTS.land }),
      shape("path", { class: "accent-lake", d: ACCENTS.lakes }),
    );
    this.hexagons.forEach((hexagon, index) => {
      const cell = shape("polygon", {
        class: "accent-hex",
        points: this.corners(hexagon, ACCENTS.size - GAP_KM),
        "data-index": String(index),
      });
      cell.style.fill = colour(hexagon.shift);
      this.cells.push(cell);
      svg.append(cell);
    });
    svg.append(this.ring);

    const labels = LABELS.map(({ voice, text, x, y }) => {
      const label = el("span", { className: "accent-label", text, attrs: { "data-voice": voice } });
      label.style.left = `${this.across(x)}%`;
      label.style.top = `${this.down(y)}%`;
      return label;
    });

    const canvas = this.map!;
    canvas.tabIndex = 0;
    canvas.setAttribute("role", "group");
    canvas.setAttribute(
      "aria-label",
      "Map of crow call pitch across North America. Arrow keys move between hexagons.",
    );
    canvas.replaceChildren(svg, ...labels, this.tip);

    svg.addEventListener("pointermove", (event) => this.point(event));
    svg.addEventListener("pointerdown", (event) => this.point(event));
    canvas.addEventListener("pointerleave", () => this.hide());
    canvas.addEventListener("focus", () => canvas.matches(":focus-visible") && this.show(this.active));
    canvas.addEventListener("blur", () => this.hide());
    canvas.addEventListener("keydown", (event) => this.step(event));
  }

  private corners(hexagon: Hexagon, radius: number): string {
    return Array.from({ length: 6 }, (_, k) => {
      const angle = (Math.PI / 180) * (60 * k + 30);
      const x = hexagon.x + radius * Math.cos(angle);
      const y = hexagon.y + radius * Math.sin(angle);
      return `${x.toFixed(0)},${y.toFixed(0)}`;
    }).join(" ");
  }

  private across(x: number): number {
    const [left, , right] = ACCENTS.box;
    return ((x - left) / (right - left)) * 100;
  }

  private down(y: number): number {
    const [, top, , bottom] = ACCENTS.box;
    return ((y - top) / (bottom - top)) * 100;
  }

  private point(event: PointerEvent): void {
    const index = (event.target as Element).getAttribute?.("data-index");
    if (index === null || index === undefined) this.hide();
    else this.show(Number(index));
  }

  private step(event: KeyboardEvent): void {
    const move = MOVES[event.key];
    if (!move) return;
    event.preventDefault();
    const from = this.hexagons[this.active];
    let best = this.active;
    let nearest = Infinity;
    this.hexagons.forEach((hexagon, index) => {
      const dx = hexagon.x - from.x;
      const dy = hexagon.y - from.y;
      const along = dx * move[0] + dy * move[1];
      const aside = Math.abs(dx * move[1]) + Math.abs(dy * move[0]);
      if (along <= 0 || aside > along) return;
      const distance = Math.hypot(dx, dy);
      if (distance < nearest) [best, nearest] = [index, distance];
    });
    this.show(best);
  }

  private show(index: number): void {
    const hexagon = this.hexagons[index];
    this.active = index;
    this.ring.setAttribute("points", this.corners(hexagon, ACCENTS.size - GAP_KM));
    this.ring.style.display = "block";
    this.tip.replaceChildren(
      el("strong", { text: hexagon.place }),
      el("span", { className: "accent-tip-value", text: `${hexagon.hz} Hz` }),
      el("span", { text: `${VOICE_NAMES[hexagon.voice]} · ${this.recordists(hexagon.people)}` }),
    );
    const x = this.across(hexagon.x);
    this.tip.style.left = `${x}%`;
    this.tip.style.top = `${this.down(hexagon.y - ACCENTS.size)}%`;
    this.tip.dataset.side = x > 70 ? "left" : x < 30 ? "right" : "middle";
    this.tip.dataset.open = "true";
  }

  private hide(): void {
    this.ring.style.display = "none";
    delete this.tip.dataset.open;
  }

  private recordists(people: number): string {
    return `${grouped(people)} recordist${people === 1 ? "" : "s"}`;
  }

  private renderTable(): void {
    if (!this.table) return;
    const head = el("tr");
    for (const name of ["Place", "Voice", "Pitch", "Recordists"]) {
      head.append(el("th", { text: name, attrs: { scope: "col" } }));
    }
    const body = el("tbody");
    for (const hexagon of [...this.hexagons].sort((a, b) => a.x - b.x)) {
      body.append(
        el(
          "tr",
          {},
          el("th", { text: hexagon.place, attrs: { scope: "row" } }),
          el("td", { text: VOICE_NAMES[hexagon.voice] }),
          el("td", { text: `${hexagon.hz} Hz` }),
          el("td", { text: grouped(hexagon.people) }),
        ),
      );
    }
    this.table.replaceChildren(
      el(
        "table",
        {},
        el("caption", {
          text: `Pitch on the map, ${this.hexagons.length} hexagons from west to east`,
        }),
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
