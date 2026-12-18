/**
 * The crow that lives on the Accents map. It sits on the wire in the panel's
 * sky until a place is pressed, flies there, lands and caws. Two sprite sheets,
 * the same pair the crow loader uses: wings while it moves, the cawing bird
 * once it has landed.
 *
 * Positions are the point its feet touch, in the stage's own pixels, so the
 * two sheets can differ in size without the bird sliding off its perch.
 */

export interface Perch {
  x: number;
  y: number;
  facing: "left" | "right";
}

const FLIGHT_MS = 620;
const NEAR_PX = 8;

export class PerchingCrow {
  private at: Perch | null = null;
  private landing = 0;

  constructor(private readonly bird: HTMLElement) {}

  /** Put the bird down without a flight: first paint, and after the page reflows. */
  settle(perch: Perch): void {
    window.clearTimeout(this.landing);
    this.bird.classList.remove("is-flying", "is-cawing");
    this.bird.classList.add("is-still");
    this.move(perch);
    this.bird.dataset.facing = perch.facing;
    void this.bird.offsetWidth;
    this.bird.classList.remove("is-still");
  }

  flyTo(perch: Perch, caw: boolean): void {
    const from = this.at;
    const quiet = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!from || quiet || Math.hypot(perch.x - from.x, perch.y - from.y) < NEAR_PX) {
      this.settle(perch);
      if (caw && !quiet) this.caw();
      return;
    }
    window.clearTimeout(this.landing);
    this.bird.classList.remove("is-cawing");
    this.bird.classList.add("is-flying");
    this.bird.dataset.facing = perch.x < from.x ? "left" : "right";
    this.move(perch);
    this.landing = window.setTimeout(() => {
      this.bird.classList.remove("is-flying");
      this.bird.dataset.facing = perch.facing;
      if (caw) this.caw();
    }, FLIGHT_MS);
  }

  private move(perch: Perch): void {
    this.at = perch;
    this.bird.style.setProperty("--x", `${perch.x.toFixed(1)}px`);
    this.bird.style.setProperty("--y", `${perch.y.toFixed(1)}px`);
  }

  private caw(): void {
    this.bird.classList.remove("is-cawing");
    void this.bird.offsetWidth;
    this.bird.classList.add("is-cawing");
  }
}
