/**
 * The board on the Findings page: every finding as a row, grouped by how hard
 * it has been checked. The rows are in the HTML, numbers and all, so a reader
 * without JavaScript loses nothing. This adds the pills that light up one kind
 * of finding at a time, and the crow that flies to whichever pill is pressed.
 */

import { el } from "./dom";
import { Perch, PerchingCrow } from "./perching-crow";

interface Targets {
  figure: Element | null;
  sky: Element | null;
  kinds: Element | null;
  hint: Element | null;
  crow: Element | null;
}

const WIRE = { across: 0.9, down: 0.885 };
const FEET_SINK_PX = 4;

export class FindingBoard {
  private readonly figure: HTMLElement | null;
  private readonly sky: HTMLElement | null;
  private readonly kinds: HTMLElement | null;
  private readonly hint: HTMLElement | null;
  private readonly crow: PerchingCrow | null;
  private readonly rows: HTMLElement[];
  private readonly buttons = new Map<string, HTMLButtonElement>();
  private pinned: string | null = null;

  constructor(targets: Targets) {
    this.figure = targets.figure as HTMLElement | null;
    this.sky = targets.sky as HTMLElement | null;
    this.kinds = targets.kinds as HTMLElement | null;
    this.hint = targets.hint as HTMLElement | null;
    this.crow = targets.crow ? new PerchingCrow(targets.crow as HTMLElement) : null;
    this.rows = Array.from(this.figure?.querySelectorAll<HTMLElement>(".finding-row") ?? []);
  }

  render(): void {
    if (!this.figure || !this.kinds || !this.rows.length) return;
    for (const [kind, name] of this.named()) this.kinds.append(this.button(kind, name));
    this.hint?.removeAttribute("hidden");
    this.crow?.settle(this.perch());
    new ResizeObserver(() => this.crow?.settle(this.perch())).observe(this.figure);
  }

  /** Each kind beside the words its rows use for it, in the order the board meets them. */
  private named(): Map<string, string> {
    const named = new Map<string, string>();
    for (const row of this.rows) {
      const kind = row.dataset.kind;
      const name = row.querySelector(".finding-kind")?.textContent?.trim();
      if (kind && name && !named.has(kind)) named.set(kind, name);
    }
    return named;
  }

  private button(kind: string, name: string): HTMLButtonElement {
    const count = this.rows.filter((row) => row.dataset.kind === kind).length;
    const button = el(
      "button",
      {
        className: "accent-layer finding-kind-button",
        attrs: {
          type: "button",
          "aria-pressed": "false",
          "aria-label": `${name}: light up ${count === 1 ? "its one finding" : `its ${count} findings`}`,
        },
      },
      el("span", { text: name }),
      el("span", { className: "finding-kind-count", text: String(count) }),
    );
    button.addEventListener("click", () => this.pin(this.pinned === kind ? null : kind));
    button.addEventListener("pointerenter", () => this.light(kind));
    button.addEventListener("pointerleave", () => this.light(this.pinned));
    button.addEventListener("focus", () => this.light(kind));
    button.addEventListener("blur", () => this.light(this.pinned));
    this.buttons.set(kind, button);
    return button;
  }

  private pin(kind: string | null): void {
    this.pinned = kind;
    for (const [key, button] of this.buttons) button.setAttribute("aria-pressed", String(key === kind));
    this.light(kind);
    this.crow?.flyTo(this.perch(), kind !== null);
  }

  private light(kind: string | null): void {
    for (const row of this.rows) {
      row.classList.toggle("is-lit", kind !== null && row.dataset.kind === kind);
      row.classList.toggle("is-dim", kind !== null && row.dataset.kind !== kind);
    }
  }

  /**
   * Where the crow's feet go: on top of the pressed pill, or the wire when
   * nothing is pressed. Pills that wrapped to a second line have another pill
   * over them and no room for a bird, so it stays on the wire and caws there.
   */
  private perch(): Perch {
    const stage = this.figure!.getBoundingClientRect();
    const button = this.pinned ? this.buttons.get(this.pinned) : undefined;
    const first = this.buttons.values().next().value;
    if (!button || !first || button.offsetTop !== first.offsetTop) {
      const sky = (this.sky ?? this.figure!).getBoundingClientRect();
      return {
        x: sky.left - stage.left + sky.width * WIRE.across,
        y: sky.top - stage.top + sky.height * WIRE.down,
        facing: "left",
      };
    }
    const box = button.getBoundingClientRect();
    const middle = box.left + box.width / 2;
    return {
      x: middle - stage.left,
      y: box.top - stage.top + FEET_SINK_PX,
      facing: middle < stage.left + stage.width / 2 ? "right" : "left",
    };
  }
}
