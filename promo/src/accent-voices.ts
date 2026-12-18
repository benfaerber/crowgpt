/**
 * The crow each place on the Accents map plays when it is pressed: three caws
 * from one Xeno-canto recording, the one nearest that place's own average
 * (tools/accent_examples.py picks and cuts them).
 *
 * One player for the whole map, so pressing a second place stops the first.
 * Whoever owns it is told which place is sounding, and when it falls quiet.
 */

import { UNSETTLED_PITCH } from "./accent-layers";
import { Place, grouped } from "./accents";
import { el } from "./dom";

const clip = (key: string) => new URL(`./assets/accents/${key}.mp3`, import.meta.url).href;

export class PlaceVoices {
  private readonly player = new Audio();
  private sounding: string | null = null;

  constructor(private readonly heard: (key: string | null) => void) {
    this.player.preload = "none";
    this.player.addEventListener("ended", () => this.settle(null));
    this.player.addEventListener("error", () => this.settle(null));
  }

  play(place: Place): void {
    this.player.src = clip(place.key);
    this.settle(place.key);
    this.player.play().catch(() => this.settle(null));
  }

  stop(): void {
    this.player.pause();
    this.settle(null);
  }

  private settle(key: string | null): void {
    if (key === this.sounding) return;
    this.sounding = key;
    this.heard(key);
  }
}

/** What a place's clip is, in a sentence, and the credit it is played under. */
export class ClipCredit {
  constructor(private readonly place: Place) {}

  sentence(): string {
    const { where, hz } = this.place.clip;
    if (this.place.key === UNSETTLED_PITCH) {
      return `Three caws recorded in ${where}, picked for how rough they are.`;
    }
    return `Three caws recorded in ${where}, at ${grouped(hz)} Hz. The average here is ${grouped(this.place.mean)}.`;
  }

  links(): HTMLElement {
    const { xc, by, licence, licenceUrl } = this.place.clip;
    return el(
      "span",
      { className: "call-credit" },
      document.createTextNode("Clip: "),
      el("a", { text: `XC${xc}`, attrs: { href: `https://xeno-canto.org/${xc}` } }),
      document.createTextNode(`, ${by} · `),
      el("a", { text: licence, attrs: { href: licenceUrl } }),
    );
  }
}
