/**
 * The figure under "Caws slow down within a run": three runs of caws drawn to
 * the same clock. A dot is where a caw starts. A ring is where it would have
 * started had the first gap held, so the distance from ring to dot is how far
 * behind an even pace the run has fallen.
 *
 * Two of the rows are archive averages. The third is the clip this site
 * already plays, and its row can be played: the dots light as their caws sound.
 */

import { el } from "./dom";
import { numbers, num, text } from "./stats";

interface Targets {
  tracks: Element | null;
  audio: Element | null;
  table: Element | null;
  toggle: Element | null;
}

const VOLUME = 0.45;
const CAW_MS = 300;
const TICK_MS = 1000;
const ROOM_MS = 250;

/** One run: when each caw starts, in milliseconds from the first. */
class Run {
  constructor(
    readonly name: string,
    readonly note: string,
    readonly onsets: number[],
  ) {}

  static fromGaps(name: string, note: string, gaps: number[]): Run {
    const onsets = [0];
    for (const gap of gaps) onsets.push(onsets[onsets.length - 1] + gap);
    return new Run(name, note, onsets);
  }

  get gaps(): number[] {
    return this.onsets.slice(1).map((onset, k) => onset - this.onsets[k]);
  }

  /** Where each caw would start had the first gap held. */
  get even(): number[] {
    return this.onsets.map((_, k) => k * this.gaps[0]);
  }

  get length(): number {
    return this.onsets[this.onsets.length - 1];
  }

  /** What pointing at a caw says. */
  about(k: number): string {
    const at = `Caw ${k + 1} starts at ${seconds(this.onsets[k])}`;
    const late = this.onsets[k] - this.even[k];
    if (k < 2) return at;
    if (late === 0) return `${at}, on an even pace`;
    return `${at}, ${Math.abs(late)} ms ${late > 0 ? "later" : "sooner"} than an even pace`;
  }

  spoken(): string {
    return `${this.name}: caws start at ${this.onsets.map(seconds).join(", ")}`;
  }
}

function seconds(ms: number): string {
  return `${(ms / 1000).toFixed(2)} s`;
}

/** A run on its wire. */
class Track {
  readonly node: HTMLElement;
  private readonly caws: HTMLElement[];
  private readonly head: HTMLElement;

  constructor(
    readonly run: Run,
    private readonly span: number,
  ) {
    this.caws = run.onsets.map((onset, k) =>
      el("span", {
        className: `run-caw${onset / span > 0.6 ? " is-far" : ""}`,
        attrs: { style: this.left(onset), "data-tip": run.about(k) },
      }),
    );
    this.head = el(
      "div",
      { className: "run-head" },
      el("span", { className: "run-name", text: run.name }),
      el("span", { className: "run-note", text: run.note }),
    );
    const wire = el(
      "div",
      { className: "run-wire", attrs: { role: "img", "aria-label": run.spoken() } },
      ...run.even.map((at) => el("span", { className: "run-ring", attrs: { style: this.left(at) } })),
      ...run.gaps.map((gap, k) =>
        el("span", {
          className: "run-gap",
          text: String(gap),
          attrs: { style: this.left((run.onsets[k] + run.onsets[k + 1]) / 2) },
        }),
      ),
      ...this.caws,
    );
    this.node = el("div", { className: "run-track" }, this.head, wire);
  }

  offer(control: HTMLElement): void {
    this.head.append(control);
  }

  /** Light the caw that is sounding at this moment of the run, if one is. */
  sound(at: number | null): void {
    this.caws.forEach((caw, k) => {
      const onset = this.run.onsets[k];
      caw.classList.toggle("is-sounding", at !== null && at >= onset && at < onset + CAW_MS);
    });
  }

  private left(ms: number): string {
    return `left: ${((100 * ms) / this.span).toFixed(2)}%`;
  }
}

/** The play button on the recorded run, and the clock that lights its dots. */
class Playback {
  private readonly button = el("button", {
    className: "accent-again run-play",
    text: "Play",
    attrs: { type: "button" },
  });
  private frame = 0;

  constructor(
    private readonly audio: HTMLAudioElement,
    private readonly track: Track,
    private readonly lead: number,
  ) {}

  mount(): void {
    this.audio.volume = VOLUME;
    this.track.offer(this.button);
    this.button.addEventListener("click", () => this.toggle());
    this.audio.addEventListener("play", () => this.started());
    this.audio.addEventListener("pause", () => this.stopped());
    this.audio.addEventListener("ended", () => this.stopped());
  }

  private toggle(): void {
    if (!this.audio.paused) {
      this.audio.pause();
      return;
    }
    this.audio.currentTime = 0;
    void this.audio.play().catch(() => this.stopped());
  }

  private started(): void {
    this.button.textContent = "Stop";
    this.track.node.classList.add("is-playing");
    const tick = () => {
      this.track.sound(this.audio.currentTime * 1000 - this.lead);
      this.frame = requestAnimationFrame(tick);
    };
    cancelAnimationFrame(this.frame);
    tick();
  }

  private stopped(): void {
    cancelAnimationFrame(this.frame);
    this.button.textContent = "Play";
    this.track.node.classList.remove("is-playing");
    this.track.sound(null);
  }
}

export class RunFigure {
  private readonly tracks: HTMLElement | null;
  private readonly audio: HTMLAudioElement | null;
  private readonly table: HTMLElement | null;
  private readonly toggle: HTMLElement | null;
  private readonly runs: Run[];
  private readonly recorded: Run;

  constructor(targets: Targets) {
    this.tracks = targets.tracks as HTMLElement | null;
    this.audio = targets.audio as HTMLAudioElement | null;
    this.table = targets.table as HTMLElement | null;
    this.toggle = targets.toggle as HTMLElement | null;
    this.recorded = new Run(
      "My own recording, Salt Lake City",
      "one clip, here to listen to",
      numbers("finding.clip.onsets"),
    );
    this.runs = [
      Run.fromGaps(
        "Archive average, first call finder",
        `${text("finding.slow.intervals.runs")} runs of six caws`,
        numbers("finding.slow.intervals"),
      ),
      Run.fromGaps(
        "Archive average, second call finder",
        `the first six caws of ${text("finding.slow.again.intervals.runs")} longer runs`,
        numbers("finding.slow.again.intervals"),
      ),
      this.recorded,
    ];
  }

  render(): void {
    if (!this.tracks) return;
    const span = Math.max(...this.runs.map((run) => run.length)) + ROOM_MS;
    for (const run of this.runs) {
      const track = new Track(run, span);
      this.tracks.append(track.node);
      if (run === this.recorded && this.audio) {
        new Playback(this.audio, track, num("finding.clip.lead")).mount();
      }
    }
    this.tracks.append(this.axis(span));
    this.table?.append(this.asTable());
    this.wireToggle();
  }

  private axis(span: number): HTMLElement {
    const ticks = Array.from({ length: Math.floor(span / TICK_MS) + 1 }, (_, k) => k * TICK_MS);
    return el(
      "div",
      { className: "run-axis", attrs: { "aria-hidden": "true" } },
      ...ticks.map((at) =>
        el("span", {
          className: "run-tick",
          text: at === 0 ? "0" : `${at / 1000} s`,
          attrs: { style: `left: ${((100 * at) / span).toFixed(2)}%` },
        }),
      ),
    );
  }

  private asTable(): HTMLElement {
    const longest = Math.max(...this.runs.map((run) => run.gaps.length));
    const steps = Array.from({ length: longest }, (_, k) => k);
    return el(
      "table",
      {},
      el("caption", { text: "Milliseconds between one caw starting and the next" }),
      el(
        "thead",
        {},
        el(
          "tr",
          {},
          el("th", { text: "Run", attrs: { scope: "col" } }),
          ...steps.map((k) => el("th", { text: `Caw ${k + 1} to ${k + 2}`, attrs: { scope: "col" } })),
        ),
      ),
      el(
        "tbody",
        {},
        ...this.runs.map((run) =>
          el(
            "tr",
            {},
            el("th", { text: `${run.name} (${run.note})`, attrs: { scope: "row" } }),
            ...steps.map((k) => el("td", { text: run.gaps[k] === undefined ? "" : String(run.gaps[k]) })),
          ),
        ),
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
