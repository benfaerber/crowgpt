/**
 * The map on the Accents page: how high crows caw, hexagon by hexagon.
 *
 * Pitch has no borders worth drawing (experiment 0344), so the map draws none.
 * What it names are places: a handful of areas that sound lower or higher than
 * what surrounds them. Pointing at a hexagon lights up the place it belongs
 * to, pressing a place keeps it lit, and the crow flies over to whichever one
 * was pressed.
 *
 * Everything a hexagon says on hover it also says to a keyboard (tab to the
 * map, then the arrow keys) and in the table behind the toggle.
 */

import { ACCENTS, Hexagon, Place, SCALE_ENDS, TONE_SHORT, grouped, pitchColour, semitonesFrom } from "./accents";
import { el } from "./dom";
import { Perch, PerchingCrow } from "./perching-crow";

const SVG = "http://www.w3.org/2000/svg";
const GAP_KM = 7;
const SOFT_KM = 13;
const START = "Utah";
const WIRE = { across: 0.9, down: 0.885 };
const FEET_PX = { inset: 26, sink: 5 };

const MOVES: Record<string, [number, number]> = {
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
};

interface Targets {
  figure: Element | null;
  sky: Element | null;
  map: Element | null;
  scale: Element | null;
  table: Element | null;
  toggle: Element | null;
  crow: Element | null;
}

function shape(tag: string, attrs: Record<string, string>): SVGElement {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

export class AccentMap {
  private readonly figure: HTMLElement | null;
  private readonly sky: HTMLElement | null;
  private readonly map: HTMLElement | null;
  private readonly scale: HTMLElement | null;
  private readonly table: HTMLElement | null;
  private readonly toggle: HTMLButtonElement | null;
  private readonly crow: PerchingCrow | null;
  private readonly hexagons = ACCENTS.hexagons;
  private readonly places = new Map(ACCENTS.places.map((place) => [place.key, place]));
  private readonly cells: SVGElement[] = [];
  private readonly buttons = new Map<string, HTMLButtonElement>();
  private readonly tip = el("div", { className: "accent-tip", attrs: { role: "status" } });
  private readonly ring = shape("polygon", { class: "accent-ring" });
  private active = Math.max(0, this.hexagons.findIndex((h) => h.where.startsWith(START)));
  private pinned: string | null = null;
  private lit: string | null = null;

  constructor(targets: Targets) {
    this.figure = targets.figure as HTMLElement | null;
    this.sky = targets.sky as HTMLElement | null;
    this.map = targets.map as HTMLElement | null;
    this.scale = targets.scale as HTMLElement | null;
    this.table = targets.table as HTMLElement | null;
    this.toggle = targets.toggle as HTMLButtonElement | null;
    this.crow = targets.crow ? new PerchingCrow(targets.crow as HTMLElement) : null;
  }

  render(): void {
    if (!this.map) return;
    this.renderScale();
    this.renderMap();
    this.renderTable();
    this.wireToggle();
    this.crow?.settle(this.perch());
    if (this.figure) new ResizeObserver(() => this.crow?.settle(this.perch())).observe(this.figure);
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
        tick(`${SCALE_ENDS.low} Hz or lower`),
        tick(`${ACCENTS.average} Hz, the average`, "accent-scale-tick-mid"),
        tick(`${SCALE_ENDS.high} Hz or higher`, "accent-scale-tick-end"),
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
        points: this.corners(hexagon, ACCENTS.size - GAP_KM - SOFT_KM),
        "data-index": String(index),
      });
      cell.style.color = pitchColour(hexagon.shift);
      this.cells.push(cell);
      svg.append(cell);
    });
    svg.append(this.ring);

    const names = el("div", { className: "accent-places" }, ...ACCENTS.places.map((p) => this.button(p)));
    const canvas = this.map!;
    canvas.tabIndex = 0;
    canvas.setAttribute("role", "group");
    canvas.setAttribute(
      "aria-label",
      "Map of crow call pitch across North America. Arrow keys move between hexagons.",
    );
    canvas.replaceChildren(svg, names, this.tip);

    svg.addEventListener("pointermove", (event) => this.point(event));
    svg.addEventListener("pointerdown", (event) => this.point(event));
    svg.addEventListener("pointerleave", () => this.hide());
    canvas.addEventListener("focus", () => canvas.matches(":focus-visible") && this.show(this.active));
    canvas.addEventListener("blur", () => this.hide());
    canvas.addEventListener("keydown", (event) => event.target === canvas && this.step(event));
  }

  private button(place: Place): HTMLButtonElement {
    const swatch = el("span", { className: "accent-place-swatch" });
    swatch.style.background = pitchColour(semitonesFrom(place.mean));
    const button = el(
      "button",
      {
        className: "accent-place",
        attrs: {
          type: "button",
          "aria-pressed": "false",
          "aria-label": `${place.name}, ${place.mean} hertz. Show its hexagons.`,
          "data-place": place.key,
        },
      },
      swatch,
      el(
        "span",
        { className: "accent-place-text" },
        el("strong", { text: place.short }),
        el("span", { text: `${place.mean} Hz · ${TONE_SHORT[place.tone]}` }),
      ),
    ) as HTMLButtonElement;
    button.style.left = `${this.across(place.x)}%`;
    button.style.top = `${this.down(place.y)}%`;
    button.addEventListener("click", () => this.pin(place.key));
    button.addEventListener("pointerenter", () => this.light(place.key));
    button.addEventListener("pointerleave", () => this.light(null));
    button.addEventListener("focus", () => this.light(place.key));
    button.addEventListener("blur", () => this.light(null));
    this.buttons.set(place.key, button);
    return button;
  }

  private pin(key: string): void {
    this.pinned = this.pinned === key ? null : key;
    this.paint();
    this.crow?.flyTo(this.perch(), this.pinned !== null);
  }

  private light(key: string | null): void {
    this.lit = key;
    this.paint();
  }

  private paint(): void {
    const key = this.lit ?? this.pinned;
    this.cells.forEach((cell, index) =>
      cell.classList.toggle("is-dim", key !== null && this.hexagons[index].place !== key),
    );
    for (const [place, button] of this.buttons) {
      button.setAttribute("aria-pressed", String(this.pinned === place));
      button.classList.toggle("is-lit", key === place);
    }
  }

  /**
   * Where the crow's feet go: the pressed place's label, or the wire when
   * nothing is pressed. On a phone the labels stack under the map with no room
   * above them, so it stays on the wire and caws from there.
   */
  private perch(): Perch {
    const stage = this.figure?.getBoundingClientRect();
    const button = this.pinned ? this.buttons.get(this.pinned) : undefined;
    if (!stage) return { x: 0, y: 0, facing: "left" };
    if (!button || getComputedStyle(button).position === "static") {
      const sky = (this.sky ?? this.figure!).getBoundingClientRect();
      return {
        x: sky.left - stage.left + sky.width * WIRE.across,
        y: sky.top - stage.top + sky.height * WIRE.down,
        facing: "left",
      };
    }
    const box = button.getBoundingClientRect();
    const onLeft = box.left + box.width / 2 < stage.left + stage.width / 2;
    return {
      x: (onLeft ? box.left + FEET_PX.inset : box.right - FEET_PX.inset) - stage.left,
      y: box.top - stage.top + FEET_PX.sink,
      facing: onLeft ? "right" : "left",
    };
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
      el("strong", { text: hexagon.where }),
      el("span", { className: "accent-tip-value", text: `${hexagon.hz} Hz` }),
      el("span", { text: `${this.placeName(hexagon)} · ${this.recordists(hexagon.people)}` }),
    );
    const x = this.across(hexagon.x);
    const svg = this.cells[index].ownerSVGElement!;
    this.tip.style.left = `${x}%`;
    this.tip.style.top = `${(this.down(hexagon.y - ACCENTS.size) / 100) * svg.clientHeight}px`;
    this.tip.dataset.side = x > 70 ? "left" : x < 30 ? "right" : "middle";
    this.tip.dataset.open = "true";
    this.light(hexagon.place);
  }

  private hide(): void {
    this.ring.style.display = "none";
    delete this.tip.dataset.open;
    this.light(null);
  }

  private placeName(hexagon: Hexagon): string {
    return this.places.get(hexagon.place)?.name ?? "";
  }

  private recordists(people: number): string {
    return `${grouped(people)} recordist${people === 1 ? "" : "s"}`;
  }

  private renderTable(): void {
    if (!this.table) return;
    const head = el("tr");
    for (const name of ["Hexagon", "Place", "Pitch", "Recordists"]) {
      head.append(el("th", { text: name, attrs: { scope: "col" } }));
    }
    const body = el("tbody");
    for (const hexagon of [...this.hexagons].sort((a, b) => a.x - b.x)) {
      body.append(
        el(
          "tr",
          {},
          el("th", { text: hexagon.where, attrs: { scope: "row" } }),
          el("td", { text: this.placeName(hexagon) }),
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
