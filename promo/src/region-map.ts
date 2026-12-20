/**
 * Reusable interactive hex map for additional corvid regions and species on the
 * Accents page: European Carrion & Hooded Crows (0628) and Global Common Ravens
 * (0629). Shares the exact visual grammar, two-colour scale, keyboard navigation
 * and accessible table toggle of AccentMap.
 */

import { grouped } from "./accents";
import { el } from "./dom";

const SVG = "http://www.w3.org/2000/svg";
const GAP_KM = 6;
const SOFT_KM = 10;

const MOVES: Record<string, [number, number]> = {
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
};

export interface RegionHex {
  x: number;
  y: number;
  people: number;
  place: string;
  where: string;
  values: Record<string, number>;
}

export interface RegionClip {
  file: string;
  species?: string;
  xc: string;
  by: string;
  where: string;
  licence: string;
  licenceUrl: string;
  hz: number;
  ms: number;
  calls: number;
  seconds: number;
}

export interface RegionPlace {
  key: string;
  name: string;
  short: string;
  people: number;
  x: number;
  y: number;
  values: Record<string, number>;
  clip?: RegionClip;
}

export interface RegionView {
  key: string;
  label: string;
  recordings: number;
  people: number;
  box: number[];
  size: number;
  averageHz: number;
  averageMs?: number;
  land: string;
  neighbours: string;
  lakes: string;
  overlayLine?: string;
  overlayLabel?: string;
  places: RegionPlace[];
  hexagons: RegionHex[];
}

export interface RegionLayer {
  readonly key: string;
  readonly label: string;
  readonly title: string;
  readonly rising?: boolean;
  readonly views?: string[];
  ticks(view: RegionView): [string, string, string];
  caution(view: RegionView): string;
  colour(values: Record<string, number>): string | null;
  reading(values: Record<string, number>): string;
  placeNote(place: RegionPlace): string;
}

interface Targets {
  figure: Element | null;
  title: Element | null;
  subtitle: Element | null;
  views?: Element | null;
  layers: Element | null;
  scale: Element | null;
  caution: Element | null;
  map: Element | null;
  credit?: Element | null;
  table: Element | null;
  toggle: Element | null;
}

function clipHref(file: string): string {
  const stem = file.replace(/\.mp3$/, "");
  return new URL(`./assets/accents/${stem}.mp3`, import.meta.url).href;
}

let activeStop: (() => void) | null = null;

function shape(tag: string, attrs: Record<string, string>): SVGElement {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}

export function poledColour(share: number): string {
  const pct = Math.min(1, Math.abs(share)) * 100;
  const pole = share < 0 ? "--accent-low" : "--accent-high";
  return `color-mix(in oklab, var(${pole}) ${pct.toFixed(0)}%, var(--accent-mid))`;
}

export class RegionMap {
  private readonly figure: HTMLElement | null;
  private readonly title: HTMLElement | null;
  private readonly subtitle: HTMLElement | null;
  private readonly viewBar: HTMLElement | null;
  private readonly layerBar: HTMLElement | null;
  private readonly scale: HTMLElement | null;
  private readonly caution: HTMLElement | null;
  private readonly map: HTMLElement | null;
  private readonly credit: HTMLElement | null;
  private readonly table: HTMLElement | null;
  private readonly toggle: HTMLButtonElement | null;
  private readonly speciesLabel: string;
  private readonly views: RegionView[];
  private readonly layers: RegionLayer[];
  private readonly player = new Audio();

  private view: RegionView;
  private layer: RegionLayer;
  private cells: SVGElement[] = [];
  private buttons = new Map<string, HTMLButtonElement>();
  private swatches = new Map<string, HTMLElement>();
  private notes = new Map<string, HTMLElement>();
  private viewButtons = new Map<string, HTMLButtonElement>();
  private layerButtons = new Map<string, HTMLButtonElement>();
  private places = new Map<string, RegionPlace>();
  private readonly tip = el("div", { className: "accent-tip", attrs: { role: "status" } });
  private readonly ring = shape("polygon", { class: "accent-ring" });
  private active = 0;
  private pinned: string | null = null;
  private lit: string | null = null;
  private sounding: string | null = null;

  constructor(speciesLabel: string, views: RegionView[], layers: RegionLayer[], targets: Targets) {
    this.speciesLabel = speciesLabel;
    this.views = views;
    this.layers = layers;
    this.view = views[0];
    this.layer = layers[0];
    this.figure = targets.figure as HTMLElement | null;
    this.title = targets.title as HTMLElement | null;
    this.subtitle = targets.subtitle as HTMLElement | null;
    this.viewBar = (targets.views as HTMLElement | null) ?? null;
    this.layerBar = targets.layers as HTMLElement | null;
    this.scale = targets.scale as HTMLElement | null;
    this.caution = targets.caution as HTMLElement | null;
    this.map = targets.map as HTMLElement | null;
    this.credit = (targets.credit as HTMLElement | null) ?? null;
    this.table = targets.table as HTMLElement | null;
    this.toggle = targets.toggle as HTMLButtonElement | null;
    this.player.preload = "none";
    this.player.addEventListener("ended", () => this.setSounding(null));
    this.player.addEventListener("error", () => this.setSounding(null));
  }

  render(): void {
    if (!this.map || !this.views.length) return;
    this.renderViewBar();
    this.wireToggle();
    this.selectView(this.views[0]);
  }

  private renderViewBar(): void {
    if (!this.viewBar || this.views.length < 2) return;
    for (const v of this.views) {
      const btn = el("button", {
        className: "accent-era",
        text: v.label,
        attrs: { type: "button", "aria-pressed": "false", "data-view": v.key },
      }) as HTMLButtonElement;
      btn.addEventListener("click", () => this.selectView(v));
      this.viewButtons.set(v.key, btn);
    }
    this.viewBar.replaceChildren(
      el("span", { className: "accent-era-label", text: "Region" }),
      ...this.viewButtons.values(),
    );
  }

  private availableLayers(): RegionLayer[] {
    return this.layers.filter((l) => !l.views || l.views.includes(this.view.key));
  }

  private selectView(view: RegionView): void {
    this.stopClip();
    this.view = view;
    this.pinned = null;
    this.lit = null;
    this.active = 0;
    this.places = new Map(view.places.map((p) => [p.key, p]));
    for (const [k, btn] of this.viewButtons) btn.setAttribute("aria-pressed", String(k === view.key));
    const avail = this.availableLayers();
    if (!avail.includes(this.layer)) this.layer = avail[0];
    this.renderLayerBar(avail);
    this.renderSvg();
    this.renderCredit();
    this.renderTable();
    this.chooseLayer(this.layer);
  }

  private renderLayerBar(avail: RegionLayer[]): void {
    if (!this.layerBar) return;
    this.layerButtons.clear();
    for (const l of avail) {
      const btn = el("button", {
        className: "accent-layer",
        text: l.label,
        attrs: { type: "button", "aria-pressed": "false", "data-layer": l.key },
      }) as HTMLButtonElement;
      btn.addEventListener("click", () => this.chooseLayer(l));
      this.layerButtons.set(l.key, btn);
    }
    this.layerBar.replaceChildren(el("div", { className: "accent-layer-row" }, ...this.layerButtons.values()));
  }

  private chooseLayer(layer: RegionLayer): void {
    this.layer = layer;
    if (this.figure) {
      this.figure.dataset.layer = layer.key;
      this.figure.dataset.view = this.view.key;
    }
    if (this.title) this.title.textContent = layer.title;
    if (this.subtitle) {
      const scope = this.views.length > 1 ? ` · ${this.view.label}` : "";
      this.subtitle.textContent = `${this.speciesLabel}${scope} · ${grouped(this.view.recordings)} recordings by ${grouped(this.view.people)} recordists`;
    }
    for (const [k, btn] of this.layerButtons) btn.setAttribute("aria-pressed", String(k === layer.key));
    this.cells.forEach((cell, i) => {
      const hex = this.view.hexagons[i];
      const col = layer.colour(hex.values);
      if (!col) {
        cell.classList.add("is-empty");
        cell.style.color = "";
      } else {
        cell.classList.remove("is-empty");
        cell.style.color = col;
      }
    });
    if (this.caution) this.caution.textContent = layer.caution(this.view);
    for (const place of this.view.places) {
      const col = layer.colour(place.values);
      this.swatches.get(place.key)?.style.setProperty("background", col ?? "var(--accent-mid)");
      const noteText = layer.placeNote(place);
      const note = this.notes.get(place.key);
      if (note) note.textContent = noteText;
      const aria = place.clip
        ? `${place.name}, ${noteText}. Show its hexagons and play a recording from there.`
        : `${place.name}, ${noteText}. Show its hexagons.`;
      this.buttons.get(place.key)?.setAttribute("aria-label", aria);
    }
    this.renderScale();
    if (this.tip.dataset.open) this.show(this.active);
  }

  private renderScale(): void {
    if (!this.scale) return;
    const [low, mid, high] = this.layer.ticks(this.view);
    const tick = (text: string, mod = "") => el("span", { className: `accent-scale-tick ${mod}`.trim(), text });
    this.scale.replaceChildren(
      el("span", { className: `accent-scale-bar${this.layer.rising ? " accent-scale-bar-rising" : ""}` }),
      el("span", { className: "accent-scale-ticks" }, tick(low), tick(mid, "accent-scale-tick-mid"), tick(high, "accent-scale-tick-end")),
    );
  }

  private renderSvg(): void {
    const [left, top, right, bottom] = this.view.box;
    const svg = shape("svg", {
      viewBox: `${left} ${top} ${right - left} ${bottom - top}`,
      class: "accent-svg",
      "aria-hidden": "true",
    });
    svg.append(
      shape("path", { class: "accent-land accent-land-far", d: this.view.neighbours }),
      shape("path", { class: "accent-land", d: this.view.land }),
    );
    if (this.view.lakes) svg.append(shape("path", { class: "accent-lake", d: this.view.lakes }));

    this.cells = [];
    this.view.hexagons.forEach((hex, idx) => {
      const cell = shape("polygon", {
        class: "accent-hex",
        points: this.corners(hex, this.view.size - GAP_KM - SOFT_KM),
        "data-index": String(idx),
      });
      this.cells.push(cell);
      svg.append(cell);
    });
    if (this.view.overlayLine) {
      svg.append(shape("path", { class: "accent-hybrid-line", d: this.view.overlayLine }));
    }
    this.ring.style.display = "none";
    svg.append(this.ring);

    this.buttons.clear();
    this.swatches.clear();
    this.notes.clear();
    const names = el("div", { className: "accent-places" }, ...this.view.places.map((p) => this.placeButton(p)));
    const canvas = this.map!;
    canvas.tabIndex = 0;
    canvas.setAttribute("role", "group");
    canvas.setAttribute("aria-label", `${this.speciesLabel} map (${this.view.label}). Arrow keys move between hexagons.`);
    canvas.replaceChildren(svg, names, this.tip);

    svg.addEventListener("pointermove", (e) => this.point(e));
    svg.addEventListener("pointerdown", (e) => this.point(e));
    svg.addEventListener("pointerleave", () => this.hide());
    canvas.onfocus = () => canvas.matches(":focus-visible") && this.show(this.active);
    canvas.onblur = () => this.hide();
    canvas.onkeydown = (e) => e.target === canvas && this.step(e);
  }

  private placeButton(place: RegionPlace): HTMLButtonElement {
    const swatch = el("span", { className: "accent-place-swatch" });
    const note = el("span", { className: "accent-place-note" });
    const children: HTMLElement[] = [
      swatch,
      el("span", { className: "accent-place-text" }, el("strong", { text: place.short }), note),
    ];
    if (place.clip) {
      children.push(
        el("span", { className: "accent-place-sound", attrs: { "aria-hidden": "true" } }, el("i"), el("i"), el("i")),
      );
    }
    const button = el(
      "button",
      {
        className: "accent-place",
        attrs: { type: "button", "aria-pressed": "false", "data-place": place.key },
      },
      ...children,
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
    this.renderCredit();
    const place = this.pinned ? this.places.get(this.pinned) : undefined;
    if (place?.clip) this.playClip(place);
    else this.stopClip();
  }

  private playClip(place: RegionPlace): void {
    if (!place.clip) return;
    if (activeStop && activeStop !== this.stopRef) activeStop();
    activeStop = this.stopRef;
    this.player.src = clipHref(place.clip.file);
    this.setSounding(place.key);
    this.player.play().catch(() => this.setSounding(null));
  }

  private readonly stopRef = () => this.stopClip();

  private stopClip(): void {
    this.player.pause();
    this.setSounding(null);
    if (activeStop === this.stopRef) activeStop = null;
  }

  private setSounding(key: string | null): void {
    if (key === this.sounding) return;
    this.sounding = key;
    for (const [pk, btn] of this.buttons) btn.classList.toggle("is-sounding", pk === key);
  }

  private clipSentence(place: RegionPlace): string {
    const clip = place.clip!;
    const count =
      clip.calls === 1
        ? "One call"
        : clip.calls === 2
          ? "Two calls"
          : clip.calls === 3
            ? "Three calls"
            : `${clip.calls} calls`;
    const sp = clip.species ? `${clip.species} — ` : "";
    const hasMs = place.values.ms !== undefined;
    const clipMs = hasMs ? `, ${clip.ms} ms` : "";
    const avgMs = hasMs ? `, ${place.values.ms} ms` : "";
    return `${sp}${count} recorded in ${clip.where}, at ${grouped(clip.hz)} Hz${clipMs}. The average here is ${grouped(place.values.hz)} Hz${avgMs}.`;
  }

  private clipLinks(clip: RegionClip): HTMLElement {
    return el(
      "span",
      { className: "call-credit" },
      document.createTextNode("Clip: "),
      el("a", { text: `XC${clip.xc}`, attrs: { href: `https://xeno-canto.org/${clip.xc}` } }),
      document.createTextNode(`, ${clip.by} · `),
      el("a", { text: clip.licence, attrs: { href: clip.licenceUrl } }),
    );
  }

  private renderCredit(): void {
    if (!this.credit) return;
    const place = this.pinned ? this.places.get(this.pinned) : undefined;
    if (!place?.clip) {
      this.credit.replaceChildren();
      return;
    }
    const again = el("button", { className: "accent-again", text: "Play again", attrs: { type: "button" } });
    again.addEventListener("click", () => this.playClip(place));
    this.credit.replaceChildren(
      el("span", { text: this.clipSentence(place) }),
      this.clipLinks(place.clip),
      again,
    );
  }

  private light(key: string | null): void {
    this.lit = key;
    this.paint();
  }

  private paint(): void {
    const key = this.lit ?? this.pinned;
    this.cells.forEach((cell, i) =>
      cell.classList.toggle("is-dim", key !== null && this.view.hexagons[i].place !== key),
    );
    for (const [pk, btn] of this.buttons) {
      btn.setAttribute("aria-pressed", String(this.pinned === pk));
      btn.classList.toggle("is-lit", key === pk);
    }
  }

  private corners(hex: RegionHex, radius: number): string {
    return Array.from({ length: 6 }, (_, k) => {
      const a = (Math.PI / 180) * (60 * k + 30);
      return `${(hex.x + radius * Math.cos(a)).toFixed(0)},${(hex.y + radius * Math.sin(a)).toFixed(0)}`;
    }).join(" ");
  }

  private across(x: number): number {
    const [left, , right] = this.view.box;
    return ((x - left) / (right - left)) * 100;
  }

  private down(y: number): number {
    const [, top, , bottom] = this.view.box;
    return ((y - top) / (bottom - top)) * 100;
  }

  private point(e: PointerEvent): void {
    const idx = (e.target as Element).getAttribute?.("data-index");
    if (idx === null || idx === undefined) this.hide();
    else this.show(Number(idx));
  }

  private step(e: KeyboardEvent): void {
    const move = MOVES[e.key];
    if (!move || !this.view.hexagons.length) return;
    e.preventDefault();
    const from = this.view.hexagons[this.active];
    let best = this.active;
    let nearest = Infinity;
    this.view.hexagons.forEach((h, i) => {
      const dx = h.x - from.x;
      const dy = h.y - from.y;
      const along = dx * move[0] + dy * move[1];
      const aside = Math.abs(dx * move[1]) + Math.abs(dy * move[0]);
      if (along <= 0 || aside > along) return;
      const d = Math.hypot(dx, dy);
      if (d < nearest) [best, nearest] = [i, d];
    });
    this.show(best);
  }

  private show(index: number): void {
    const hex = this.view.hexagons[index];
    if (!hex) return;
    this.active = index;
    this.ring.setAttribute("points", this.corners(hex, this.view.size - GAP_KM));
    this.ring.style.display = "block";
    const pname = this.places.get(hex.place)?.name ?? "";
    this.tip.replaceChildren(
      el("strong", { text: hex.where }),
      el("span", { className: "accent-tip-value", text: this.layer.reading(hex.values) }),
      el("span", { text: `${pname} · ${grouped(hex.people)} recordists` }),
    );
    const x = this.across(hex.x);
    const svg = this.cells[index].ownerSVGElement!;
    this.tip.style.left = `${x}%`;
    this.tip.style.top = `${(this.down(hex.y - this.view.size) / 100) * svg.clientHeight}px`;
    this.tip.dataset.side = x > 70 ? "left" : x < 30 ? "right" : "middle";
    this.tip.dataset.open = "true";
    this.light(hex.place);
  }

  private hide(): void {
    this.ring.style.display = "none";
    delete this.tip.dataset.open;
    this.light(null);
  }

  private renderTable(): void {
    if (!this.table) return;
    const tables: HTMLElement[] = [];
    const clipped = this.view.places.filter((p) => p.clip);
    if (clipped.length) {
      const voiceHead = el("tr");
      for (const col of ["Region", "What it plays", "Recording"]) {
        voiceHead.append(el("th", { text: col, attrs: { scope: "col" } }));
      }
      const voiceBody = el("tbody");
      for (const p of clipped) {
        voiceBody.append(
          el(
            "tr",
            {},
            el("th", { text: p.name, attrs: { scope: "row" } }),
            el("td", { text: this.clipSentence(p) }),
            el("td", {}, this.clipLinks(p.clip!)),
          ),
        );
      }
      tables.push(
        el(
          "table",
          {},
          el("caption", { text: `The recording each region plays (${this.view.label})` }),
          el("thead", {}, voiceHead),
          voiceBody,
        ),
      );
    }

    const avail = this.availableLayers();
    const head = el("tr");
    for (const col of ["Region", ...avail.map((l) => l.label), "Recordists"]) {
      head.append(el("th", { text: col, attrs: { scope: "col" } }));
    }
    const body = el("tbody");
    for (const p of this.view.places) {
      body.append(
        el(
          "tr",
          {},
          el("th", { text: p.name, attrs: { scope: "row" } }),
          ...avail.map((l) => el("td", { text: l.placeNote(p) })),
          el("td", { text: grouped(p.people) }),
        ),
      );
    }
    tables.push(
      el(
        "table",
        {},
        el("caption", { text: `${this.speciesLabel} (${this.view.label}) by region` }),
        el("thead", {}, head),
        body,
      ),
    );
    this.table.replaceChildren(...tables);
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
