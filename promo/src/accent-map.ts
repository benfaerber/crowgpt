/**
 * The map on the Accents page: how crows caw, hexagon by hexagon. It has two
 * layers, how high and how rough, and a pair of pills switches between them.
 *
 * Pitch has no borders worth drawing (experiment 0344), so the map draws none.
 * What it names are places: a handful of areas that sound lower or higher than
 * what surrounds them. Pointing at a hexagon lights up the place it belongs
 * to, pressing a place keeps it lit and plays a crow recorded there, and the
 * crow on the wire flies over to whichever one was pressed.
 *
 * Everything a hexagon says on hover it also says to a keyboard (tab to the
 * map, then the arrow keys) and in the table behind the toggle.
 */

import { GROUPS, LAYERS, Layer, LayerGroup } from "./accent-layers";
import { ClipCredit, PlaceVoices } from "./accent-voices";
import { ACCENTS, Hexagon, Place, grouped } from "./accents";
import { el } from "./dom";
import { Perch, PerchingCrow } from "./perching-crow";
import timescaleDoc from "./timescale.json";

interface EraCell {
  hz: number;
  shift: number;
  rasp: number;
  people: number;
}

interface EraSlice {
  key: string;
  label: string;
  recordings: number;
  people: number;
  note: string;
  cells: Record<string, EraCell>;
}

const ERAS: EraSlice[] = (timescaleDoc as { eras: EraSlice[] }).eras;

const SVG = "http://www.w3.org/2000/svg";
const GAP_KM = 7;
const SOFT_KM = 13;
const START = "Utah";
const WIRE = { across: 0.9, down: 0.885 };
const STRIPE_KM = 26;
const DOUBT = "accent-doubt";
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
  title: Element | null;
  subtitle?: Element | null;
  layers: Element | null;
  eras?: Element | null;
  map: Element | null;
  scale: Element | null;
  caution: Element | null;
  table: Element | null;
  toggle: Element | null;
  crow: Element | null;
  credit: Element | null;
}

function shape(tag: string, attrs: Record<string, string>): SVGElement {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

export class AccentMap {
  private readonly figure: HTMLElement | null;
  private readonly sky: HTMLElement | null;
  private readonly title: HTMLElement | null;
  private readonly subtitle: HTMLElement | null;
  private readonly defaultSubtitle: string;
  private readonly switcher: HTMLElement | null;
  private readonly eraBar: HTMLElement | null;
  private readonly map: HTMLElement | null;
  private readonly scale: HTMLElement | null;
  private readonly caution: HTMLElement | null;
  private readonly table: HTMLElement | null;
  private readonly toggle: HTMLButtonElement | null;
  private readonly crow: PerchingCrow | null;
  private readonly credit: HTMLElement | null;
  private readonly voices = new PlaceVoices((key) => this.sound(key));
  private readonly hexagons = ACCENTS.hexagons;
  private readonly places = new Map(ACCENTS.places.map((place) => [place.key, place]));
  private readonly cells: SVGElement[] = [];
  private readonly buttons = new Map<string, HTMLButtonElement>();
  private readonly swatches = new Map<string, HTMLElement>();
  private readonly notes = new Map<string, HTMLElement>();
  private readonly choices = new Map<string, HTMLButtonElement>();
  private readonly eraButtons = new Map<string, HTMLButtonElement>();
  private readonly finer = new Map<string, HTMLButtonElement>();
  private readonly remembered = new Map<string, Layer>();
  private readonly finerRow = el("div", { className: "accent-sublayers", attrs: { role: "group" } });
  private layer: Layer = LAYERS[0];
  private era: EraSlice | null = null;
  private readonly tip = el("div", { className: "accent-tip", attrs: { role: "status" } });
  private readonly ring = shape("polygon", { class: "accent-ring" });
  private active = Math.max(0, this.hexagons.findIndex((h) => h.where.startsWith(START)));
  private pinned: string | null = null;
  private lit: string | null = null;

  constructor(targets: Targets) {
    this.figure = targets.figure as HTMLElement | null;
    this.sky = targets.sky as HTMLElement | null;
    this.title = targets.title as HTMLElement | null;
    this.subtitle = (targets.subtitle as HTMLElement | null) ?? null;
    this.defaultSubtitle = this.subtitle?.textContent ?? "";
    this.switcher = targets.layers as HTMLElement | null;
    this.eraBar = (targets.eras as HTMLElement | null) ?? null;
    this.map = targets.map as HTMLElement | null;
    this.scale = targets.scale as HTMLElement | null;
    this.caution = targets.caution as HTMLElement | null;
    this.table = targets.table as HTMLElement | null;
    this.toggle = targets.toggle as HTMLButtonElement | null;
    this.crow = targets.crow ? new PerchingCrow(targets.crow as HTMLElement) : null;
    this.credit = targets.credit as HTMLElement | null;
  }

  render(): void {
    if (!this.map) return;
    this.renderSwitch();
    this.renderEras();
    this.renderMap();
    this.renderTable();
    this.wireToggle();
    this.choose(this.layer);
    this.crow?.settle(this.perch());
    if (this.figure) new ResizeObserver(() => this.crow?.settle(this.perch())).observe(this.figure);
  }

  private renderEras(): void {
    if (!this.eraBar) return;
    const allBtn = el("button", {
      className: "accent-era",
      text: "All years",
      attrs: { type: "button", "aria-pressed": "true", "data-era": "all" },
    }) as HTMLButtonElement;
    allBtn.addEventListener("click", () => this.chooseEra(null));
    this.eraButtons.set("all", allBtn);
    for (const slice of ERAS) {
      const btn = el("button", {
        className: "accent-era",
        text: slice.label,
        attrs: { type: "button", "aria-pressed": "false", "data-era": slice.key },
      }) as HTMLButtonElement;
      btn.addEventListener("click", () => this.chooseEra(slice));
      this.eraButtons.set(slice.key, btn);
    }
    this.eraBar.replaceChildren(
      el("span", { className: "accent-era-label", text: "Years" }),
      ...this.eraButtons.values(),
    );
  }

  private chooseEra(slice: EraSlice | null): void {
    this.era = slice;
    if (slice && this.layer.group === "model") {
      // Model layers are fit over all years; switch back to Pitch when picking a historical slice
      this.layer = LAYERS[0];
    }
    this.choose(this.layer);
  }

  private effectiveHex(index: number): Hexagon | null {
    const base = this.hexagons[index];
    if (!this.era || this.layer.group === "model") return base;
    const cell = this.era.cells[String(index)];
    if (!cell) return null;
    return { ...base, hz: cell.hz, shift: cell.shift, rasp: cell.rasp, people: cell.people };
  }

  private renderSwitch(): void {
    if (!this.switcher) return;
    for (const group of GROUPS) {
      const choice = el("button", {
        className: "accent-layer",
        text: group.label,
        attrs: { type: "button", "aria-pressed": "false", "data-layer": group.key },
      }) as HTMLButtonElement;
      choice.addEventListener("click", () => this.choose(this.remembered.get(group.key) ?? group.layers[0]));
      this.choices.set(group.key, choice);
    }
    const row = el("div", { className: "accent-layer-row" }, ...this.choices.values());
    this.switcher.replaceChildren(row, this.finerRow);
  }

  /** The second row: the layers under the chosen pill, when it has more than one. */
  private renderFiner(group: LayerGroup): void {
    this.finer.clear();
    this.finerRow.hidden = group.layers.length < 2;
    if (this.finerRow.hidden) return this.finerRow.replaceChildren();
    this.finerRow.setAttribute("aria-label", `What the ${group.label.toLowerCase()} was asked`);
    for (const layer of group.layers) {
      const choice = el("button", {
        className: "accent-sublayer",
        text: layer.label,
        attrs: { type: "button", "aria-pressed": String(layer === this.layer), "data-sublayer": layer.key },
      }) as HTMLButtonElement;
      choice.addEventListener("click", () => this.choose(layer));
      this.finer.set(layer.key, choice);
    }
    this.finerRow.replaceChildren(el("span", { className: "accent-sublayers-asks", text: group.asks }), ...this.finer.values());
  }

  /** Repaint everything that depends on which measure the map shows. */
  private choose(layer: Layer): void {
    const group = GROUPS.find((candidate) => candidate.key === layer.group) ?? GROUPS[0];
    const moved = this.layer.group !== layer.group || this.finer.size === 0;
    this.layer = layer;
    if (group.key === "model") this.era = null;
    this.remembered.set(group.key, layer);
    if (this.figure) {
      this.figure.dataset.layer = group.key;
      this.figure.dataset.sublayer = layer.key;
      this.figure.dataset.era = this.era?.key ?? "all";
    }
    if (this.title) this.title.textContent = layer.title;
    if (this.subtitle) {
      this.subtitle.textContent = this.era
        ? `American Crow · ${grouped(this.era.recordings)} recordings by ${grouped(this.era.people)} people (${this.era.label})`
        : this.defaultSubtitle;
    }
    for (const [key, choice] of this.choices) choice.setAttribute("aria-pressed", String(key === group.key));
    for (const [key, btn] of this.eraButtons) btn.setAttribute("aria-pressed", String(key === (this.era?.key ?? "all")));
    if (moved) this.renderFiner(group);
    for (const [key, choice] of this.finer) choice.setAttribute("aria-pressed", String(key === layer.key));
    this.cells.forEach((cell, index) => {
      const hexagon = this.effectiveHex(index);
      if (!hexagon) {
        cell.classList.add("is-empty");
        cell.style.color = "";
        cell.removeAttribute("mask");
        return;
      }
      cell.classList.remove("is-empty");
      cell.style.color = layer.colour(hexagon);
      if (layer.doubts(hexagon.place) && !this.era) cell.setAttribute("mask", `url(#${DOUBT})`);
      else cell.removeAttribute("mask");
    });
    if (this.caution) this.caution.textContent = this.era ? this.era.note : layer.caution;
    for (const place of ACCENTS.places) this.describe(place);
    this.map?.setAttribute(
      "aria-label",
      `Map of ${layer.subject} across North America. Arrow keys move between hexagons.`,
    );
    this.renderScale();
    if (this.tip.dataset.open) this.show(this.active);
  }

  private describe(place: Place): void {
    const note = this.layer.placeNote(place);
    this.swatches.get(place.key)?.style.setProperty("background", this.layer.placeColour(place));
    const text = this.notes.get(place.key);
    if (text) text.textContent = note;
    this.buttons
      .get(place.key)
      ?.setAttribute("aria-label", `${place.name}, ${note}. Show its hexagons and play a crow recorded there.`);
  }

  private renderScale(): void {
    if (!this.scale) return;
    const tick = (text: string, modifier = "") =>
      el("span", { className: `accent-scale-tick ${modifier}`.trim(), text });
    const [low, middle, high] = this.layer.ticks;
    this.scale.replaceChildren(
      el("span", { className: `accent-scale-bar${this.layer.rising ? " accent-scale-bar-rising" : ""}` }),
      el(
        "span",
        { className: "accent-scale-ticks" },
        tick(low),
        tick(middle, "accent-scale-tick-mid"),
        tick(high, "accent-scale-tick-end"),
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
      this.stripes(),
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
      this.cells.push(cell);
      svg.append(cell);
    });
    svg.append(this.ring);

    const names = el("div", { className: "accent-places" }, ...ACCENTS.places.map((p) => this.button(p)));
    const canvas = this.map!;
    canvas.tabIndex = 0;
    canvas.setAttribute("role", "group");
    canvas.replaceChildren(svg, names, this.tip);

    svg.addEventListener("pointermove", (event) => this.point(event));
    svg.addEventListener("pointerdown", (event) => this.point(event));
    svg.addEventListener("pointerleave", () => this.hide());
    canvas.addEventListener("focus", () => canvas.matches(":focus-visible") && this.show(this.active));
    canvas.addEventListener("blur", () => this.hide());
    canvas.addEventListener("keydown", (event) => event.target === canvas && this.step(event));
  }

  /** Diagonal stripes over the whole map, which a doubted hexagon is cut down to. */
  private stripes(): SVGElement {
    const [left, top, right, bottom] = ACCENTS.box;
    const pattern = shape("pattern", {
      id: `${DOUBT}-stripes`,
      patternUnits: "userSpaceOnUse",
      width: String(2 * STRIPE_KM),
      height: String(2 * STRIPE_KM),
      patternTransform: "rotate(45)",
    });
    pattern.append(shape("rect", { width: String(STRIPE_KM), height: String(2 * STRIPE_KM), fill: "#fff" }));
    const mask = shape("mask", {
      id: DOUBT,
      maskUnits: "userSpaceOnUse",
      x: String(left),
      y: String(top),
      width: String(right - left),
      height: String(bottom - top),
    });
    mask.append(
      shape("rect", {
        x: String(left),
        y: String(top),
        width: String(right - left),
        height: String(bottom - top),
        fill: `url(#${DOUBT}-stripes)`,
      }),
    );
    const defs = shape("defs", {});
    defs.append(pattern, mask);
    return defs;
  }

  private button(place: Place): HTMLButtonElement {
    const swatch = el("span", { className: "accent-place-swatch" });
    const note = el("span", { className: "accent-place-note" });
    const button = el(
      "button",
      {
        className: "accent-place",
        attrs: { type: "button", "aria-pressed": "false", "data-place": place.key },
      },
      swatch,
      el("span", { className: "accent-place-text" }, el("strong", { text: place.short }), note),
      el("span", { className: "accent-place-sound", attrs: { "aria-hidden": "true" } }, el("i"), el("i"), el("i")),
    ) as HTMLButtonElement;
    this.swatches.set(place.key, swatch);
    this.notes.set(place.key, note);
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
    this.credited();
    const place = this.pinned ? this.places.get(this.pinned) : undefined;
    if (place) this.voices.play(place);
    else this.voices.stop();
  }

  /** Which place's crow is sounding, if any: its pill shows it. */
  private sound(key: string | null): void {
    for (const [place, button] of this.buttons) button.classList.toggle("is-sounding", place === key);
  }

  /** Under the map: what the pressed place is playing and whose recording it is. */
  private credited(): void {
    if (!this.credit) return;
    const place = this.pinned ? this.places.get(this.pinned) : undefined;
    if (!place) {
      this.credit.replaceChildren();
      return;
    }
    const credit = new ClipCredit(place);
    const again = el("button", { className: "accent-again", text: "Play again", attrs: { type: "button" } });
    again.addEventListener("click", () => this.voices.play(place));
    this.credit.replaceChildren(el("span", { text: credit.sentence() }), credit.links(), again);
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
    const base = this.hexagons[index];
    const hexagon = this.effectiveHex(index);
    this.active = index;
    this.ring.setAttribute("points", this.corners(base, ACCENTS.size - GAP_KM));
    this.ring.style.display = "block";
    if (!hexagon) {
      this.tip.replaceChildren(
        el("strong", { text: base.where }),
        el("span", { className: "accent-tip-value", text: `Too few recordings in ${this.era?.label ?? "this era"}` }),
        el("span", { text: this.placeName(base) }),
      );
    } else {
      this.tip.replaceChildren(
        el("strong", { text: hexagon.where }),
        el("span", { className: "accent-tip-value", text: this.layer.reading(hexagon) }),
        el("span", { text: `${this.placeName(hexagon)} · ${this.recordists(hexagon.people)}` }),
      );
    }
    const x = this.across(base.x);
    const svg = this.cells[index].ownerSVGElement!;
    this.tip.style.left = `${x}%`;
    this.tip.style.top = `${(this.down(base.y - ACCENTS.size) / 100) * svg.clientHeight}px`;
    this.tip.dataset.side = x > 70 ? "left" : x < 30 ? "right" : "middle";
    this.tip.dataset.open = "true";
    this.light(base.place);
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
    const voices = el("tbody");
    for (const place of ACCENTS.places) {
      const credit = new ClipCredit(place);
      voices.append(
        el(
          "tr",
          {},
          el("th", { text: place.name, attrs: { scope: "row" } }),
          el("td", { text: credit.sentence() }),
          el("td", {}, credit.links()),
        ),
      );
    }
    const voiceHead = el("tr");
    for (const name of ["Place", "What it plays", "Recording"]) {
      voiceHead.append(el("th", { text: name, attrs: { scope: "col" } }));
    }
    const head = el("tr");
    for (const name of ["Hexagon", "Place", ...LAYERS.map((layer) => layer.column), "Recordists"]) {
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
          ...LAYERS.map((layer) => el("td", { text: layer.reading(hexagon) })),
          el("td", { text: grouped(hexagon.people) }),
        ),
      );
    }
    this.table.replaceChildren(
      el(
        "table",
        {},
        el("caption", { text: "The crow each place plays when it is pressed" }),
        el("thead", {}, voiceHead),
        voices,
      ),
      el(
        "table",
        {},
        el("caption", {
          text: `Pitch, roughness and the model's guesses on the map, ${this.hexagons.length} hexagons from west to east`,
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
