/** The CrowGPT page: a chat where every reply is a freshly generated call.
 *
 * The visitor's side is a row of quick-reply chips, one per item the server's
 * menu offers; a press becomes their bubble, CrowGPT "types" while the clip is
 * fetched or generated, and the reply arrives as a voice note. The thread
 * lives only in this tab: the clips are the demo shelf's, not anybody's to keep.
 *
 * The field server keeps a shelf per choice, including each region, so a press
 * usually answers at once; when the shelf is bare it becomes a live job and
 * this polls. Each press spends a single-use Turnstile token. The copy a field
 * server serves at /promo presses without one when that server neither has a
 * key nor requires one, which is what a local `make field` is; the public build
 * never does.
 */

import "./styles.css";
import "./crowgpt-chat.css";

import { CrowLoader } from "./crow-loader";
import { DemoChallenge } from "./demo-challenge";
import { el } from "./dom";
import { NavMenu } from "./nav-menu";
import { VoiceNote } from "./voice-note";

interface MenuItem {
  key: string;
  label: string;
  model: string;
  call_type: string | null;
  region?: string;
}

interface DemoMenu {
  items: MenuItem[];
  regions?: (MenuItem & { region: string })[];
  turnstile_site_key?: string | null;
  turnstile_required?: boolean;
}

interface Generation {
  id: number;
  state: "queued" | "running" | "done" | "failed";
  seed: number;
  model: string;
  call_type: string | null;
  region?: string;
  duration_sec?: number;
  clip?: string;
  ahead?: number;
}

class Refused extends Error {
  constructor(readonly status: number) {
    super(`${status}`);
  }
}

const POLL_MS = 3000;
const FRESH_SECONDS = 30;
const REGIONAL_SECONDS = 60;

const ASK: Record<string, string> = {
  "alarm call": "Sound the alarm! An alarm call, please.",
  call: "Just a normal call, please.",
  begging: "Can you beg like a fledgling?",
  song: "Sing me a song.",
};

const COLOUR: Record<string, string> = {
  "alarm call": "#f27070",
  call: "#6ea8fe",
  begging: "#efb057",
  song: "#c58af9",
};

class DemoApi {
  constructor(private readonly base: string) {}

  async menu(): Promise<DemoMenu> {
    const response = await this.fetch("/api/demo/menu");
    if (!response.ok) throw new Refused(response.status);
    return response.json();
  }

  async generate(key: string, token: string): Promise<Generation> {
    const response = await this.fetch(`/api/demo/generate/${key}`, {
      method: "POST",
      body: new URLSearchParams(token ? { "cf-turnstile-response": token } : {}),
    });
    if (!response.ok) throw new Refused(response.status);
    return response.json();
  }

  async generation(id: number): Promise<Generation> {
    const response = await this.fetch(`/api/demo/generations/${id}`);
    if (!response.ok) throw new Refused(response.status);
    return response.json();
  }

  clipUrl(generation: Generation): string {
    return `${this.base}${generation.clip}`;
  }

  private fetch(path: string, options?: RequestInit): Promise<Response> {
    return fetch(`${this.base}${path}`, { ...options, signal: AbortSignal.timeout(10000) });
  }
}

/** The perched crow in the header, and the little ones beside its bubbles. */
class Voice {
  private speakers = 0;

  constructor(private readonly avatar: HTMLElement, private readonly presence: HTMLElement) {}

  status(text: string): void {
    this.presence.textContent = text;
  }

  speaking(row: HTMLElement, speaking: boolean): void {
    if (row.classList.contains("is-speaking") === speaking) return;
    row.classList.toggle("is-speaking", speaking);
    this.speakers += speaking ? 1 : -1;
    this.avatar.classList.toggle("is-speaking", this.speakers > 0);
  }
}

class CrowChat {
  private readonly api = new DemoApi(__FIELD_API__);
  private readonly challenge = new DemoChallenge();
  private readonly controls: (HTMLButtonElement | HTMLSelectElement)[] = [];
  private readonly notes: VoiceNote[] = [];
  private readonly voice: Voice;
  private token = "";
  private verified = false;
  private busy = false;
  private offline = false;

  constructor(
    private readonly thread: HTMLElement,
    private readonly chipRow: HTMLElement,
    private readonly hint: HTMLElement,
    private readonly verify: HTMLElement,
    avatar: HTMLElement,
    presence: HTMLElement,
  ) {
    this.voice = new Voice(avatar, presence);
  }

  async mount(): Promise<void> {
    let menu: DemoMenu;
    let siteKey: string | undefined;
    try {
      menu = await this.api.menu();
      const unverifiedAllowed = __FIELD_API__ === "" && !menu.turnstile_required;
      if (!menu.turnstile_site_key && !unverifiedAllowed) return this.goOffline();
      siteKey = menu.turnstile_site_key ?? undefined;
    } catch {
      return this.goOffline();
    }
    const chips = menu.items.map((item) => this.chip(item));
    this.controls.push(...chips);
    this.chipRow.replaceChildren(...chips);
    if (menu.regions?.length) {
      this.chipRow.append(this.regionPicker(menu.regions));
      need("#chat-region-note").hidden = false;
      need("[data-greeting]").textContent =
        "Caw! Try the Interior West, then the Northeast. Hear a difference?";
    }
    this.verified = siteKey !== undefined;
    if (!siteKey) return this.refresh();
    this.refresh();
    try {
      await this.challenge.mount(this.verify, siteKey, (token) => {
        this.token = token;
        this.refresh();
      }, () => this.goOffline());
    } catch {
      this.goOffline();
    }
  }

  private chip(item: MenuItem): HTMLButtonElement {
    const chip = el("button", {
      className: "chat-chip",
      text: item.label,
      attrs: { type: "button", "data-key": item.key },
    });
    if (item.call_type && COLOUR[item.call_type]) chip.style.setProperty("--chip", COLOUR[item.call_type]);
    chip.addEventListener("click", () => void this.ask(item));
    return chip;
  }

  private regionPicker(regions: NonNullable<DemoMenu["regions"]>): HTMLElement {
    const select = el("select", {
      attrs: { id: "chat-region", "aria-describedby": "chat-region-help" },
    });
    for (const item of regions) {
      const option = el("option", { text: item.region, attrs: { value: item.key } });
      option.selected = item.region === "Interior West";
      select.append(option);
    }
    const make = el("button", {
      className: "chat-chip", text: "Make a caw", attrs: { type: "submit" },
    });
    const form = el("form", { className: "chat-region" },
      el("div", { className: "chat-region-heading" },
        el("label", { text: "Caw by region", attrs: { for: select.id } }),
        el("span", { text: "Experimental" })),
      select, make,
      el("p", { text: "Utah is in the Interior West. The background sound can vary by region, too.",
        attrs: { id: "chat-region-help" } }));
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const item = regions.find((choice) => choice.key === select.value);
      if (item) void this.ask(item);
    });
    this.controls.push(select, make);
    return form;
  }

  private ready(): boolean {
    return !this.offline && !this.busy && (!this.verified || this.token !== "");
  }

  private refresh(): void {
    for (const control of this.controls) control.disabled = !this.ready();
    if (this.offline) return;
    if (this.busy) this.hint.textContent = "CrowGPT is answering…";
    else if (this.verified && !this.token) this.hint.textContent = "One quick check that you're a human, not a crow…";
    else this.hint.textContent = "Ask for:";
    this.voice.status(this.busy ? "cawing…" : "perched · speaks fluent crow");
  }

  private async ask(item: MenuItem): Promise<void> {
    if (!this.ready()) return;
    const token = this.token;
    this.token = ""; // single-use, spent even when the request fails
    this.busy = true;
    this.refresh();
    const prompt = item.call_type ? ASK[item.call_type] : undefined;
    this.mine(prompt ?? `${item.label}, please.`);
    const typing = this.typing();
    let loader: CrowLoader | null = null;
    try {
      let generation = await this.api.generate(item.key, token);
      while (generation.state === "queued" || generation.state === "running") {
        // The usual completion chime is itself a caw. Keep it out of a
        // regional comparison so the only bird heard is the requested one.
        if (!loader) loader = typing.load(!item.region);
        typing.say(generation.ahead
          ? `generating… ${generation.ahead} ahead of you`
          : item.region ? "generating a fresh caw, usually about a minute…"
            : "generating a fresh one, about half a minute…");
        const seconds = item.region ? REGIONAL_SECONDS : FRESH_SECONDS;
        loader.estimate(generation.ahead ? undefined : seconds);
        await new Promise((resolve) => window.setTimeout(resolve, POLL_MS));
        generation = await this.api.generation(generation.id);
      }
      if (loader && generation.state === "done") {
        typing.say("done!");
        await loader.finish();
      } else {
        loader?.stop();
      }
      typing.row.remove();
      if (generation.state === "failed") this.bot("That one came out garbled on the server. Ask me again?");
      else await this.reply(item, generation);
    } catch (error) {
      loader?.stop();
      typing.row.remove();
      if (error instanceof Refused && error.status === 429) {
        this.bot("That's a lot of crow for one hour. Come back a little later and I'll caw again.");
      } else {
        this.goOffline();
      }
    } finally {
      loader?.stop();
      this.busy = false;
      this.challenge.reset();
      this.refresh();
    }
  }

  private async reply(item: MenuItem, generation: Generation): Promise<void> {
    if (generation.region !== item.region || generation.model !== item.model) {
      this.bot("I got the wrong reply. Please try again.");
      return;
    }
    const row = this.botRow();
    const note = new VoiceNote(this.api.clipUrl(generation), generation.seed,
      (speaking) => this.voice.speaking(row, speaking));
    note.onPlay(() => this.notes.forEach((other) => other !== note && other.stop()));
    this.notes.push(note);
    const model = item.model === "crowgpt2" ? "CrowGPT2" : "CrowGPT";
    const what = item.region ? `${item.region} caw` : item.call_type ?? "caw";
    const bubble = el("div", { className: "chat-bubble chat-bubble-bot chat-bubble-voice" },
      note.root,
      el("p", { className: "chat-meta", text: `${what} · generated by ${model} · seed ${generation.seed}` }));
    row.append(bubble);
    this.scroll();
    await note.load();
    note.play();
  }

  private mine(text: string): void {
    const row = el("li", { className: "chat-row chat-row-me" },
      el("div", { className: "chat-bubble chat-bubble-me", text }));
    this.thread.append(row);
    this.scroll();
  }

  private bot(text: string): void {
    const row = this.botRow();
    row.append(el("div", { className: "chat-bubble chat-bubble-bot", text }));
    this.scroll();
  }

  private botRow(): HTMLElement {
    const row = el("li", { className: "chat-row chat-row-bot" },
      el("span", { className: "chat-avatar", attrs: { "aria-hidden": "true" } }));
    this.thread.append(row);
    return row;
  }

  private typing(): { row: HTMLElement; say: (text: string) => void; load: (announce: boolean) => CrowLoader } {
    const label = el("span", { className: "chat-typing-label", text: "cawing…" });
    const dots = el("span", { className: "chat-typing", attrs: { "aria-hidden": "true" } },
      el("span"), el("span"), el("span"));
    const bubble = el("div", { className: "chat-bubble chat-bubble-bot" }, dots, label);
    const row = this.botRow();
    row.append(bubble);
    this.scroll();
    return {
      row,
      say: (text) => { label.textContent = text; },
      load: (announce) => {
        const loader = new CrowLoader(announce);
        dots.remove();
        bubble.prepend(loader.root);
        loader.start();
        this.scroll();
        return loader;
      },
    };
  }

  private goOffline(): void {
    if (this.offline) return;
    this.offline = true;
    this.token = "";
    this.refresh();
    this.chipRow.replaceChildren();
    queueMicrotask(() => this.challenge.remove());
    this.voice.status("roosting · offline");
    this.hint.textContent = "";
    this.hint.append("The chat is offline right now. The examples ",
      el("a", { text: "on the project page", attrs: { href: "./#crowgpt-preview" } }), " still play.");
    this.bot("I'm off the wire right now: the server that runs me isn't answering. Try me again a little later.");
  }

  private scroll(): void {
    this.thread.scrollTo({ top: this.thread.scrollHeight, behavior: "smooth" });
  }
}

function need<T extends HTMLElement>(selector: string): T {
  const node = document.querySelector<T>(selector);
  if (!node) throw new Error(`crowgpt page is missing ${selector}`);
  return node;
}

void new CrowChat(
  need("#chat-thread"),
  need("#chat-chips"),
  need("#chat-hint"),
  need("#chat-verify"),
  need("#chat-avatar"),
  need("#chat-presence"),
).mount();

NavMenu.mountOn(".subpage > .nav");
