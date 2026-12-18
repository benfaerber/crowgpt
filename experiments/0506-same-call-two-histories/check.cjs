"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { firefox } = require("../../promo/node_modules/playwright");
const file = path.join(
  process.env.DATA_DIR || path.resolve(__dirname, "../../data"),
  "experiments",
  path.basename(__dirname),
  "index.html",
);
const url = pathToFileURL(file).href;

async function exercise(page) {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("request", (r) => {
    if (r.url().split("#")[0] !== url && !r.url().startsWith("data:")) errors.push(r.url().slice(0, 100));
  });
  await page.goto(url);
  page.setDefaultTimeout(9000);
  const loc = (s) => page.locator(s);
  assert.match(await loc("#summary").textContent(), /14 of 15/);
  assert.match(await loc("#current").textContent(), /Begging/);
  assert.match(await loc("#why").textContent(), /44.0/);
  assert.equal(await loc("#shared button").count(), 50);
  assert.equal(await loc("#pools .ended").count(), 39);
  const checkPlayback = async (panel, speed) => {
    await page.evaluate(() => {
      const a = document.getElementById("player");
      a.muted = true;
      window.events = [];
      for (const name of ["playing", "ended", "error"])
        a.addEventListener(name, () => window.events.push(name), { once: true });
    });
    await loc(panel + " select").selectOption(speed);
    await loc(panel + " .listen").click();
    await page.waitForFunction(() => events.includes("ended") || events.includes("error"));
    assert.deepEqual(await page.evaluate(() => events), ["playing", "ended"]);
    assert.equal(await loc(panel + " .listen").textContent(), "Play opening");
    assert(
      await page.evaluate(
        (speed) => document.getElementById("player").playbackRate === Number(speed),
        speed,
      ),
    );
  };
  await checkPlayback("#same-file", ".25");
  await loc("#mistake").click();
  assert.match(await loc("#decision").textContent(), /Wrong/);
  await loc("#mistake").click();
  const b = loc("#shared button");
  await b.first().click();
  await page.keyboard.press("ArrowRight");
  assert.equal(await b.nth(1).getAttribute("aria-pressed"), "true");
  await loc("#same-file .prev").click();
  assert.equal(await b.first().getAttribute("aria-pressed"), "true");
  await loc("#pools button").nth(42).click();
  await loc("#one-file .next").click();
  assert.match(await loc("#one-file .source").textContent(), /Spectrum checked/);
  await checkPlayback("#one-file", "1");
  await loc("#one-file details summary").first().click();
  assert(await loc("#one-file details p").first().isVisible());
  const totals = await page.evaluate(() => {
    const { modes, night, clips } = JSON.parse(document.getElementById("dataset").textContent);
    const q = (s) => document.querySelector(s);
    function insist(t, x) {
      if (!t) throw Error(x);
    }
    let matches = 0,
      stageViews = 0,
      sources = new Set();
    function clip(panel, r) {
      const f = r.file;
      insist(q(panel + " .file").textContent.endsWith(f.name), "file");
      insist(q(panel + " .spec").hidden === (f.clip === null), "missing sound");
      insist(q(panel + " .transport").hidden === (f.clip === null), "missing transport");
      if (f.clip === null) return;
      sources.add(f.clip);
      insist(q(panel).dataset.clip === String(f.clip), "clip");
      insist(
        q(panel + " .source").textContent.includes("Spectrum checked") === Boolean(f.check),
        "checked",
      );
      insist(
        q(panel + " img")
          .getAttribute("src")
          .endsWith(clips[f.clip].spec),
        "matched spectrum",
      );
    }
    for (const tab of q("#modes").children) {
      tab.click();
      const list = modes[tab.dataset.mode];
      for (const [k, m] of list.entries()) {
        const s = q("#pair");
        s.selectedIndex = k;
        s.dispatchEvent(new Event("change"));
        const rows = m.groups.flatMap((g) => g.rows);
        const buttons = document.querySelectorAll("#shared button");
        insist(rows.length === buttons.length, "rows");
        const right = m.contrast > 0;
        insist(q("#decision").textContent.startsWith(right ? "Correct" : "Wrong"), "decision");
        for (const [i, b] of buttons.entries()) {
          b.click();
          matches++;
          insist(b.getAttribute("aria-pressed") === "true", "lost selection");
          const r = rows[i];
          clip("#same-file", r);
          const choices = q("#same-file .choices").children;
          for (const [j, [n, t]] of r.choices.entries()) {
            insist(choices[j].lastChild.textContent === "Start " + n + " that day", "index");
            insist(
              choices[j].children[1].textContent.startsWith(
                t < 0 ? "Waited" : "Interrupted at " + (t / 1e6).toFixed(2),
              ),
              "time",
            );
          }
        }
      }
    }
    for (const [i, button] of [...q("#stages").children].entries()) {
      button.click();
      const rows = night.flatMap((v) => v.rows);
      for (const [j, b] of document.querySelectorAll("#pools button").entries()) {
        b.click();
        stageViews++;
        const r = rows[j];
        clip("#one-file", r);
        const event = r.events[i >> 1].at(i % 2 ? -1 : 0);
        const expected = event[0] + " " + (event[1] >= 0 ? "×" : "W");
        insist(q("#one-file .marked").textContent === expected, "marker");
        insist(b.textContent === expected.at(-1), "stop");
        insist(
          document.querySelectorAll("#one-file .trail span").length === r.events.flat().length,
          "trial count",
        );
      }
    }
    return [matches, stageViews, sources.size];
  });
  assert.deepEqual(totals, [1094, 320, 615]);
  await loc('#modes [data-mode="main"]').click();
  for (const width of [1390, 1150, 970, 840, 761, 760, 610, 520, 390, 360, 320]) {
    await page.emulateMedia({ colorScheme: width > 840 ? "light" : "dark" });
    await page.setViewportSize({ width, height: 900 });
    const issues = await page.evaluate(() => {
      const problems = [];
      for (const tab of document.querySelectorAll("#modes button")) {
        tab.click();
        if (document.documentElement.scrollWidth > innerWidth) problems.push("body");
        for (const node of document.querySelectorAll(
          "button,select,.pool,.choices,.spec,.source,.file,.choices>div",
        )) {
          if (!node.getBoundingClientRect().width) continue;
          if (
            node.scrollWidth > node.clientWidth + 1 ||
            node.getBoundingClientRect().right > innerWidth + 1
          )
            problems.push(node.outerHTML.slice(0, 80));
        }
      }
      return problems;
    });
    assert.deepEqual(issues, [], "width " + width + " " + JSON.stringify(issues));
  }
  await page.goto(url + "#miss");
  await page.waitForFunction(() => document.getElementById("decision").textContent.startsWith("Wrong"));
  await page.goto(url + "#older");
  await page.waitForFunction(() => document.getElementById("summary").textContent.startsWith("19 of 23"));
  assert.deepEqual(errors, []);
  console.log(
    "Verified",
    totals,
    "paired choices, overnight views, clips. Offline media, keyboard and 11 widths passed.",
  );
}
(async () => {
  const browser = await firefox.launch({ headless: true });
  try {
    await exercise(await browser.newPage({ offline: true, viewport: { width: 1200, height: 900 } }));
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
