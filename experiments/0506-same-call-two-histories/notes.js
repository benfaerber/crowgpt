"use strict";
(() => {
  const data = JSON.parse(document.getElementById("dataset").textContent);
  const { modes, night, clips, rate } = data;
  const id = (s) => document.getElementById(s);
  const label = {
    SO: "Song",
    DC: "Distance",
    LT: "Long Tonal",
    TE: "Tet",
    TU: "Tuck",
    TH: "Thuk",
    AG: "Aggression",
    DI: "Distress",
    WH: "Whine",
    NE: "Nest",
    BE: "Begging",
  };
  const pad = (i) => String(i).padStart(2, "0");
  const pct = (n) => ((n > 0 ? "+" : "") + Number((n * 100).toFixed(1)).toFixed(1)).replace("-", "−");
  const count = (g, side) => g.rows.filter((r) => r.choices[side][1] < 0).length;
  const el = (tag, txt, cls) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (txt !== undefined) n.textContent = txt;
    return n;
  };
  function bar(title, n, den, cls) {
    const node = el("div", null, "rate " + cls);
    const line = el("i");
    const fill = el("b");
    fill.style.width = (100 * n) / den + "%";
    line.append(fill);
    node.append(el("span", title), line, el("span", n + " / " + den));
    return node;
  }
  function pressed(group, test) {
    for (const [i, b] of [...id(group).children].entries())
      b.setAttribute("aria-pressed", String(test(b, i)));
  }
  function action(rt) {
    return rt < 0 ? "Waited" : "Interrupted at " + (rt / 1e6).toFixed(2) + " s";
  }
  function mark(parent, cls, text, description, index, select) {
    const b = el("button", null, cls);
    b.type = "button";
    b.setAttribute("aria-label", description);
    b.append(el("span", text));
    b.addEventListener("click", () => select(index));
    parent.append(b);
    return b;
  }
  function move(buttons, status, step, select) {
    const k = (status + buttons.length + step) % buttons.length;
    select(k);
  }
  function navigate(container, getButtons, select) {
    container.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      const buttons = getButtons();
      const k = buttons.indexOf(event.target);
      if (k < 0) return;
      event.preventDefault();
      move(buttons, k, event.key === "ArrowRight" ? 1 : -1, (n) => {
        select(n);
        buttons[n].focus();
      });
    });
  }

  const player = id("player");
  let active = null,
    animation = 0,
    generation = 0;
  function stop() {
    generation++;
    player.pause();
    cancelAnimationFrame(animation);
    if (active) {
      const a = active;
      a.querySelector(".listen").textContent = "Play opening";
      a.querySelector(".cursor").style.left = "0";
      a.querySelector(".clock").textContent = a.dataset.duration;
      active = null;
    }
  }
  function setSpeed() {
    if (!active) return;
    player.preservesPitch = false;
    player.playbackRate = Number(active.querySelector("select").value);
  }
  function progress() {
    if (!active) return;
    const percent = Math.min(1, Math.max(0, player.currentTime / Number(active.dataset.seconds)));
    active.querySelector(".cursor").style.left = 100 * percent + "%";
    animation = requestAnimationFrame(progress);
  }
  player.addEventListener("ended", () => {
    if (player.ended) stop();
  });
  async function play(panel) {
    const same = active === panel;
    stop();
    if (same) return;
    const token = generation;
    active = panel;
    const clip = clips[Number(panel.dataset.clip)];
    player.src = "data:audio/wav;base64," + clip.audio;
    setSpeed();
    panel.querySelector(".listen").textContent = "Stop";
    try {
      await player.play();
      if (token !== generation) return;
      progress();
    } catch (e) {
      if (token !== generation) return;
      stop();
      panel.querySelector(".clock").textContent = "Unavailable";
    }
  }
  function initPanel(panel) {
    panel.append(id("detail").content.cloneNode(true));
    panel.querySelector(".listen").addEventListener("click", () => play(panel));
    panel.querySelector("select").addEventListener("change", () => {
      if (active === panel) setSpeed();
    });
  }
  function excerpt(panel, file, title, entry) {
    if (active === panel) stop();
    const q = (s) => panel.querySelector("." + s);
    q("entry").textContent = entry;
    q("kind").textContent = title;
    q("file").textContent = "Stimulus  ·  " + file.name;
    q("choices").replaceChildren();
    const missing = file.clip === null;
    panel.classList.toggle("unknown", missing);
    q("transport").hidden = missing;
    q("spec").hidden = missing;
    q("source").replaceChildren();
    if (missing) {
      delete panel.dataset.clip;
      panel.querySelector("img").removeAttribute("src");
      q("source").append(
        el("strong", "No unique source opening. "),
        "The recording list could not be resolved for this file. Both choices still count in the comparison.",
      );
      return;
    }
    panel.dataset.clip = file.clip;
    const clip = clips[file.clip];
    const duration = clip.frames / rate;
    panel.dataset.seconds = String(duration);
    panel.dataset.duration = Math.round(duration * 1000) + " ms";
    q("clock").textContent = panel.dataset.duration;
    const img = panel.querySelector("img");
    img.src = "data:image/webp;base64," + clip.spec;
    img.alt =
      "Spectrogram of the opening " + panel.dataset.duration + " of " + title + ", from 0 to 10 kHz";
    if (file.check) {
      const [r, next] = file.check;
      q("source").append(
        el("strong", "Spectrum checked. "),
        "Correlation " +
          r.toFixed(3) +
          " with the reference, versus " +
          next.toFixed(3) +
          " for the next candidate. ",
      );
    } else {
      q("source").append(
        el("strong", "Inferred opening. "),
        "The filename points to this recording. There is no reference spectrum for this file. ",
      );
    }
    const note = clip.frames < clip.length ? "First 650 ms of a longer source. " : "";
    q("source").append(note + "The original trial used a six-second sequence.");
  }
  const paired = id("same-file"),
    overnight = id("one-file");
  initPanel(paired);
  initPanel(overnight);
  let mode = "main",
    position = 7,
    row = 0,
    buttons = [],
    flat = [],
    stage = 2,
    voice = 0,
    sounds = [];
  const bird = (k) => "Bird " + pad(k);
  const group = (m) => modes[mode][m];
  const names = (m) => m.listeners.map(pad).join(" & ");
  function explainChoice(r, ids) {
    const left = r.choices[0][1] < 0,
      right = r.choices[1][1] < 0;
    if (left !== right)
      return [
        (left ? "left" : "right") + " only",
        pad(ids[left ? 0 : 1]),
        "Only " + bird(ids[left ? 0 : 1]) + " waited",
      ];
    return left ? ["", "++", "Both waited"] : ["blank", "×", "Both interrupted"];
  }
  function selectRow(k) {
    row = k;
    for (const [i, b] of buttons.entries()) b.setAttribute("aria-pressed", String(i === k));
    const { r, idx, item } = flat[k],
      m = group(position);
    excerpt(
      paired,
      r.file,
      label[item.call] + " · file " + pad(idx + 1) + " of " + item.rows.length,
      "Shared stimulus  /  Neither bird could earn food",
    );
    for (const [i, b] of m.listeners.entries()) {
      const [n, rt] = r.choices[i];
      const d = el("div");
      d.append(
        el("strong", bird(b), i ? "right" : "left"),
        el("span", action(rt)),
        el("span", "Start " + n + " that day", "small"),
      );
      paired.querySelector(".choices").append(d);
    }
  }
  function showPair(k) {
    position = k;
    const m = group(k);
    id("pair").selectedIndex = k;
    buttons = [];
    flat = [];
    id("current").replaceChildren(
      el("b", "Current target · " + label[m.task]),
      el("span", "Test dates " + m.gap + " days apart", "small"),
    );
    id("shared").replaceChildren();
    const ids = m.listeners;
    const math = [];
    for (const [j, g] of m.groups.entries()) {
      const container = el("div", null, "pool");
      const head = el("div", null, "pool-header");
      const title = label[g.call];
      head.append(
        el("h3", title),
        el(
          "span",
          mode === "older" ? "More recent for " + pad(ids[j]) : "Yesterday’s target for " + pad(ids[j]),
          j ? "right" : "left",
        ),
      );
      container.append(head);
      if (mode === "older") {
        container.append(
          el(
            "div",
            "Last reward · " + ids.map((i, s) => pad(i) + " " + g.lag[s] + " days ago").join("  /  "),
            "label-note",
          ),
        );
      }
      const waits = ids.map((b, i) => count(g, i));
      for (const [i, b] of ids.entries())
        container.append(bar(bird(b), waits[i], g.rows.length, i ? "right" : "left"));
      math.push("(" + waits[j] + " − " + waits[1 - j] + ") / " + g.rows.length);
      const grid = el("div", null, "pool-grid");
      grid.setAttribute("role", "group");
      grid.setAttribute("aria-label", title + " decisions");
      for (const [n, r] of g.rows.entries()) {
        const [cls, txt, desc] = explainChoice(r, ids);
        buttons.push(
          mark(
            grid,
            cls,
            txt,
            title + " file " + (n + 1) + ". " + desc + (r.file.clip === null ? ". No audio" : ""),
            flat.length,
            selectRow,
          ),
        );
        flat.push({ r, idx: n, item: g });
      }
      container.append(el("div", "Waits on shared files", "bar-note"), grid);
      id("shared").append(container);
    }
    id("key").textContent =
      "Select a file below either call type. " +
      ids.map(pad).join(" or ") +
      " means only that bird waited. ++ means both waited. × means both interrupted.";
    const right = m.contrast > 1e-12;
    id("decision").textContent = right ? "Correct assignment" : "Wrong assignment";
    id("decision").className = right ? "hit" : "miss";
    id("why").textContent =
      "Average advantage " + pct(m.contrast) + " percentage points for the more recent rule.";
    id("math").textContent =
      "For this comparison, average " +
      math.join(" and ") +
      ". The result is " +
      pct(m.contrast) +
      " percentage points.";
    id("mistake").hidden = mode !== "main";
    id("mistake").textContent = right ? "See the wrong prediction" : "Back to 04 and 05";
    let initial = flat.findIndex(
      ({ r }) => r.file.clip !== null && r.choices[0][1] < 0 !== r.choices[1][1] < 0,
    );
    if (initial < 0) initial = flat.findIndex(({ r }) => r.file.clip !== null);
    selectRow(Math.max(0, initial));
  }
  function showMode(tag, k) {
    mode = tag;
    const list = modes[tag];
    const total = list.filter((m) => m.contrast > 1e-12).length;
    const text = {
      main: "Both birds were learning the same new target. Each call type below was one bird’s target yesterday.",
      voice:
        "Keep named voices only if this voice and call type together were never eligible for either listener. Four comparisons still have shared files on both sides.",
      older:
        "Both birds had earned food for both types at least two days earlier, in opposite orders. Six pairs shared enough exact filenames.",
    };
    id("summary").replaceChildren(el("strong", total + " of " + list.length + " correct. "), text[tag]);
    pressed("modes", (b) => b.dataset.mode === tag);
    id("pair").replaceChildren();
    for (const m of list) {
      const extra = tag === "older" ? " · " + m.groups.map((g) => g.call).join("/ ") : "";
      id("pair").append(new Option(names(m) + " · " + label[m.task] + extra));
    }
    showPair(k ?? (tag === "main" ? 7 : 0));
  }
  id("modes").addEventListener("click", (e) => {
    const mode = e.target.dataset.mode;
    if (mode) showMode(mode);
  });
  id("pair").addEventListener("change", (e) => showPair(e.target.selectedIndex));
  id("mistake").addEventListener("click", () =>
    showPair(group(position).contrast > 0 ? modes.main.findIndex((m) => m.contrast < 0) : 7),
  );
  paired.querySelector(".prev").addEventListener("click", () => move(buttons, row, -1, selectRow));
  paired.querySelector(".next").addEventListener("click", () => move(buttons, row, 1, selectRow));
  navigate(id("shared"), () => buttons, selectRow);

  const dayName = ["Reversal", "Return"];
  const stageEvent = (r) => r.events[stage < 2 ? 0 : 1].at(stage % 2 ? -1 : 0);
  const voiceName = (k) => (k < 4 ? "Exception " : "Stable ") + ((k % 4) + 1);
  function selectNight(k) {
    voice = k;
    for (const [i, b] of sounds.entries()) b.setAttribute("aria-pressed", String(k === i));
    const index = Math.floor(k / 10),
      file = k % 10,
      g = night[index],
      r = g.rows[file];
    excerpt(
      overnight,
      r.file,
      voiceName(index) + " · file " + pad(file + 1),
      g.unknown ? "Distance call  /  Unknown voice" : "Distance call  /  One listener",
    );
    const focus = stageEvent(r);
    for (const [day, v] of r.events.entries()) {
      const eligible = day > 0 || g.stable;
      const line = el("div");
      line.append(el("strong", dayName[day]), el("span", eligible ? "Eligible" : "No reward possible"));
      const strip = el("div", null, "trail");
      const all = el("details", null, "log");
      all.append(el("summary", "All " + v.length + " " + (v.length === 1 ? "trial" : "trials")));
      for (const event of v) {
        const [n, rt, flag] = event;
        const dot = el("span", n + " " + (rt >= 0 ? "×" : "W"), event === focus ? "marked" : "");
        dot.setAttribute(
          "aria-label",
          "Start " + n + ", " + action(rt) + (event === focus ? ", selected" : ""),
        );
        strip.append(dot);
        const info =
          rt >= 0 ? "" : eligible ? (flag ? " · reward flag on" : " · reward flag off") : " · ineligible";
        all.append(el("p", "Start " + n + " · " + action(rt) + info, "small"));
      }
      line.append(strip, all);
      if (v.includes(focus)) {
        const [n, rt, flag] = focus;
        line.append(
          el(
            "strong",
            "Start " +
              n +
              " · " +
              action(rt) +
              (rt >= 0 || !eligible ? "" : flag ? " · flag on" : " · flag off"),
            "small",
          ),
        );
      }
      overnight.querySelector(".choices").append(line);
    }
  }
  function showStage(s) {
    stage = s;
    pressed("stages", (_, j) => j === s);
    id("phase").textContent =
      (s % 2 ? "Last" : "First") +
      " presentation of each filename that day. " +
      (s < 2
        ? "Waiting could earn food only for the stable voices."
        : "Both groups could earn food again.");
    sounds = [];
    id("pools").replaceChildren();
    for (let h = 0; h < 2; h++) {
      const list = night.slice(h * 4, h * 4 + 4);
      const container = el("div", null, "pool");
      const head = el("div", null, "pool-header");
      const name = h ? "Stable" : s >= 2 ? "Former exceptions" : "Exceptions";
      head.append(el("h3", name), el("span", h || s >= 2 ? "Eligible" : "Ineligible"));
      const stops = list.flatMap((g) => g.rows).filter((r) => stageEvent(r)[1] >= 0).length;
      container.append(head, bar("Interrupted", stops, 40, ""));
      for (const [i, group] of list.entries()) {
        const grid = el("div", null, "voice-line");
        grid.append(el("b", i + 1));
        for (const [j, r] of group.rows.entries()) {
          const rt = stageEvent(r)[1];
          const description = voiceName(h * 4 + i) + ", file " + (j + 1) + ". " + action(rt);
          sounds.push(
            mark(
              grid,
              rt >= 0 ? "ended" : "",
              rt >= 0 ? "×" : "W",
              description,
              sounds.length,
              selectNight,
            ),
          );
        }
        container.append(grid);
      }
      id("pools").append(container);
    }
    selectNight(voice);
  }
  for (const [s, b] of [...id("stages").children].entries())
    b.addEventListener("click", () => showStage(s));
  overnight.querySelector(".prev").addEventListener("click", () => move(sounds, voice, -1, selectNight));
  overnight.querySelector(".next").addEventListener("click", () => move(sounds, voice, 1, selectNight));
  navigate(id("pools"), () => sounds, selectNight);
  function route() {
    const hash = location.hash;
    if (["#miss", "#older", "#voice"].includes(hash)) {
      if (hash === "#miss")
        showMode(
          "main",
          modes.main.findIndex((m) => m.contrast < 0),
        );
      else showMode(hash.slice(1));
      id("pairs").scrollIntoView();
    }
  }
  for (const [name, url] of data.credits) {
    const link = el("a", name);
    link.href = url;
    link.rel = "noopener noreferrer";
    id("credits").append(link);
  }
  showMode("main");
  showStage(2);
  window.addEventListener("hashchange", route);
  route();
})();
