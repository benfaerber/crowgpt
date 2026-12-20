import { test, expect } from "@playwright/test";

test("the front page leads to each long read, and each page has its section", async ({ page }) => {
  await page.goto("/");
  for (const [href, id] of [["./crows.html", "poe"], ["./app.html", "app"], ["./cawscout.html", "cawscout"], ["./cawdex.html", "cawdex"], ["./accents.html", "accents"], ["./findings.html", "findings"]]) {
    await expect(page.locator(`main a[href="${href}"]`).first()).toBeVisible();
    await page.goto(href.replace("./", "/"));
    await expect(page.locator(`#${id} h1`)).toBeVisible();
    await page.goto("/");
  }
});

test("an old link to a moved section follows it to its new page", async ({ page }) => {
  await page.goto("/#results");
  await expect(page).toHaveURL(/\/cawdex\.html#results$/);
  await expect(page.locator("#auc-chart > *").first()).toBeVisible();
});

test("an anchor still on the front page stays there", async ({ page }) => {
  await page.goto("/#cawscout");
  await expect(page).toHaveURL(/\/#cawscout$/);
});

test("the accents page draws its map and says what a hexagon holds", async ({ page }) => {
  await page.goto("/accents.html");
  const fig = page.locator("#accent-map-figure");
  await expect(fig.locator(".accent-hex").first()).toBeVisible();
  await fig.locator(".accent-hex").first().hover();
  await expect(fig.locator(".accent-tip")).toContainText("Hz");
  await expect(page.locator(".range-row[data-tone]")).toHaveCount(6);
  await page.locator("#accent-ranges-toggle").click();
  await expect(page.locator("#accent-ranges-table tbody tr")).toHaveCount(6);
});

test("pressing a place on the accents map lights only its hexagons", async ({ page }) => {
  await page.goto("/accents.html");
  const fig = page.locator("#accent-map-figure");
  await expect(fig.locator(".accent-place")).toHaveCount(6);
  const florida = fig.locator('.accent-place[data-place="florida"]');
  await florida.click();
  await page.mouse.move(0, 0);
  await expect(florida).toHaveAttribute("aria-pressed", "true");
  const lit = await fig.locator(".accent-hex:not(.is-dim)").count();
  expect(lit).toBeGreaterThan(0);
  expect(lit).toBeLessThan(await fig.locator(".accent-hex").count());
  await florida.click();
  await page.mouse.move(0, 0);
  await expect(fig.locator(".accent-hex.is-dim")).toHaveCount(0);
});

test("the accents map switches between pitch and roughness", async ({ page }) => {
  await page.goto("/accents.html");
  const fig = page.locator("#accent-map-figure");
  const pitch = fig.locator('.accent-layer[data-layer="pitch"]');
  const rough = fig.locator('.accent-layer[data-layer="rough"]');
  const coast = fig.locator('.accent-place[data-place="coast"]');
  const florida = fig.locator('.accent-place[data-place="florida"]');
  const title = page.locator("#accent-sky-title");
  await expect(pitch).toHaveAttribute("aria-pressed", "true");
  await expect(florida).toContainText("Hz");
  const before = await fig.locator(".accent-hex").first().getAttribute("style");

  await rough.click();
  await expect(rough).toHaveAttribute("aria-pressed", "true");
  await expect(pitch).toHaveAttribute("aria-pressed", "false");
  await expect(title).toHaveText("How rough crows caw, place by place");
  await expect(coast).toContainText("dB rougher");
  await expect(fig.locator(".accent-scale-tick").first()).toContainText("rougher");
  expect(await fig.locator(".accent-hex").first().getAttribute("style")).not.toBe(before);

  await pitch.click();
  await expect(title).toHaveText("How high crows caw, place by place");
  await expect(florida).toContainText("Hz");
  expect(await fig.locator(".accent-hex").first().getAttribute("style")).toBe(before);
});

test("the accents map shows a model's guess as a third layer", async ({ page }) => {
  await page.goto("/accents.html");
  const fig = page.locator("#accent-map-figure");
  const model = fig.locator('.accent-layer[data-layer="model"]');
  const coast = fig.locator('.accent-place[data-place="coast"]');
  await expect(fig.locator(".accent-layer")).toHaveCount(3);
  const before = await fig.locator(".accent-hex").first().getAttribute("style");

  await model.click();
  await expect(model).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#accent-sky-title")).toHaveText("How western crows sound to a model, place by place");
  await expect(coast).toContainText("chance of West");
  await expect(fig.locator(".accent-scale-tick").first()).toContainText("90% West or more");
  await expect(fig.locator(".accent-scale-tick").last()).toContainText("10% West or less");
  await expect(page.locator("#accent-caution")).toContainText("not a measurement");
  await expect(fig.locator(".accent-hex[mask]")).toHaveCount(0);
  expect(await fig.locator(".accent-hex").first().getAttribute("style")).not.toBe(before);
  await fig.locator(".accent-hex").first().hover();
  await expect(fig.locator(".accent-tip")).toContainText("chance of West");

  await page.locator("#accent-map-toggle").click();
  await expect(page.locator("#accent-map-table table").last().locator("thead th")).toHaveCount(9);
  await expect(page.locator("#model h2")).toBeVisible();
});

test("the model layer breaks the West into three regions on a second row", async ({ page }) => {
  await page.goto("/accents.html");
  const fig = page.locator("#accent-map-figure");
  const finer = fig.locator(".accent-sublayer");
  const title = page.locator("#accent-sky-title");
  const coast = fig.locator('.accent-place[data-place="coast"]');
  await expect(fig.locator(".accent-sublayers")).toBeHidden();

  await fig.locator('.accent-layer[data-layer="model"]').click();
  await expect(finer).toHaveCount(4);
  await expect(fig.locator('.accent-sublayer[data-sublayer="west"]')).toHaveAttribute("aria-pressed", "true");

  await fig.locator('.accent-sublayer[data-sublayer="california"]').click();
  await expect(title).toHaveText("Where crows sound like California to a model");
  const california = await fig.locator(".accent-hex").first().getAttribute("style");

  await fig.locator('.accent-sublayer[data-sublayer="coast"]').click();
  await expect(fig.locator('.accent-layer[data-layer="model"]')).toHaveAttribute("aria-pressed", "true");
  await expect(title).toHaveText("Where crows sound like the Northwest coast to a model");
  await expect(coast).toContainText("% Northwest coast");
  await fig.locator(".accent-hex").first().hover();
  await expect(fig.locator(".accent-tip")).toContainText("chance of the Northwest coast");
  await page.mouse.move(0, 0);
  await expect(fig.locator(".accent-scale-bar-rising")).toBeVisible();
  await expect(fig.locator(".accent-scale-tick").last()).toContainText("50% or more");
  await expect(page.locator("#accent-caution")).toContainText("17%");
  await expect(page.locator("#accent-caution")).toContainText("Columbia River north");
  await expect(page.locator("#accent-caution")).not.toContainText("checked a second time");
  expect(await fig.locator(".accent-hex").first().getAttribute("style")).not.toBe(california);

  await fig.locator('.accent-layer[data-layer="pitch"]').click();
  await expect(fig.locator(".accent-sublayers")).toBeHidden();
  await fig.locator('.accent-layer[data-layer="model"]').click();
  await expect(fig.locator('.accent-sublayer[data-sublayer="coast"]')).toHaveAttribute("aria-pressed", "true");
  await expect(title).toHaveText("Where crows sound like the Northwest coast to a model");
});

test("the pitch layer marks the Northwest coast as not settled, and roughness does not", async ({ page }) => {
  await page.goto("/accents.html");
  const fig = page.locator("#accent-map-figure");
  const coast = fig.locator('.accent-place[data-place="coast"]');
  const striped = fig.locator(".accent-hex[mask]");
  await expect(coast).toContainText("pitch not settled");
  await expect(page.locator("#accent-caution")).toContainText("Striped");
  const doubted = await striped.count();
  expect(doubted).toBeGreaterThan(0);
  expect(doubted).toBeLessThan(await fig.locator(".accent-hex").count());

  await fig.locator('.accent-layer[data-layer="rough"]').click();
  await expect(striped).toHaveCount(0);
  await expect(coast).toContainText("dB rougher");
  await expect(page.locator("#accent-caution")).toContainText("three regions");
});

test("the American Crow map timescale switches between historical and modern eras", async ({ page }) => {
  await page.goto("/accents.html");
  const fig = page.locator("#accent-map-figure");
  const eras = fig.locator(".accent-era");
  await expect(eras).toHaveCount(4);
  await expect(fig.locator('.accent-era[data-era="all"]')).toHaveAttribute("aria-pressed", "true");

  await fig.locator('.accent-era[data-era="1948-2015"]').click();
  await expect(fig.locator('.accent-era[data-era="1948-2015"]')).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#accent-sky-sub")).toContainText("1948–2015");
  await expect(page.locator("#accent-caution")).toContainText("0627");
  expect(await fig.locator(".accent-hex.is-empty").count()).toBeGreaterThan(0);

  await fig.locator('.accent-era[data-era="all"]').click();
  await expect(fig.locator(".accent-hex.is-empty")).toHaveCount(0);
});

test("the Europe and Common Raven maps render hexagons, play clips, and switch layers and continents", async ({ page, request }) => {
  await page.goto("/accents.html");
  await page.evaluate(() => {
    const played: string[] = [];
    (window as unknown as { played: string[] }).played = played;
    HTMLMediaElement.prototype.play = function () {
      played.push(this.src);
      return Promise.resolve();
    };
  });

  const eu = page.locator("#europe-map-figure");
  expect(await eu.locator(".accent-hex").count()).toBeGreaterThan(100);
  await expect(eu.locator(".accent-hybrid-line")).toHaveCount(1);
  await eu.locator('.accent-layer[data-layer="species"]').click();
  await expect(page.locator("#europe-sky-title")).toContainText("Carrion Crow against Hooded Crow");
  await expect(eu.locator('.accent-place[data-place="uk"]')).toContainText("% Hooded");

  const euPlace = eu.locator('.accent-place[data-place="france_iberia"]');
  await euPlace.click();
  await expect(euPlace).toHaveClass(/is-sounding/);
  await expect(page.locator("#europe-credit")).toContainText("The average here is");
  await expect(page.locator("#europe-credit a[href^=\"https://xeno-canto.org/\"]")).toHaveText(/^XC\d+$/);
  await expect(page.locator("#europe-credit a[href^=\"https://creativecommons.org/licenses/\"]")).toBeVisible();

  const raven = page.locator("#raven-map-figure");
  expect(await raven.locator(".accent-hex").count()).toBeGreaterThan(100);
  await raven.locator('.accent-layer[data-layer="california"]').click();
  await expect(page.locator("#raven-sky-title")).toContainText("California clade");

  const cal = raven.locator('.accent-place[data-place="NA_Cal_SW"]');
  await cal.click();
  await expect(cal).toHaveClass(/is-sounding/);
  await expect(euPlace).not.toHaveClass(/is-sounding/);
  await expect(page.locator("#raven-credit")).toContainText("The average here is");
  await expect(page.locator("#raven-credit a[href^=\"https://xeno-canto.org/\"]")).toHaveText(/^XC\d+$/);
  await page.locator("#raven-credit").getByRole("button", { name: "Play again" }).click();

  await raven.locator('.accent-era[data-view="eu"]').click();
  await expect(page.locator("#raven-sky-sub")).toContainText("Europe");
  await expect(raven.locator('.accent-layer[data-layer="california"]')).toHaveCount(0);
  await expect(page.locator("#raven-credit")).toBeHidden();

  const euRaven = raven.locator('.accent-place[data-place="eu_north"]');
  await euRaven.click();
  await expect(euRaven).toHaveClass(/is-sounding/);
  await expect(page.locator("#raven-credit a[href^=\"https://xeno-canto.org/\"]")).toHaveText(/^XC\d+$/);

  const played = await page.evaluate(() => (window as unknown as { played: string[] }).played);
  expect(played).toHaveLength(4);
  for (const src of played) {
    const answer = await request.get(src);
    expect(answer.ok(), src).toBeTruthy();
  }

  await page.locator("#raven-map-toggle").click();
  const ravenVoiceRows = page.locator("#raven-map-table table").first().locator("tbody tr");
  await expect(ravenVoiceRows).toHaveCount(3);
  for (const row of await ravenVoiceRows.all()) {
    await expect(row.locator('a[href^="https://xeno-canto.org/"]')).toHaveCount(1);
  }
});

test("pressing a place on the accents map plays a crow recorded there and credits it", async ({ page }) => {
  await page.goto("/accents.html");
  await page.evaluate(() => {
    const played: string[] = [];
    (window as unknown as { played: string[] }).played = played;
    HTMLMediaElement.prototype.play = function () {
      played.push(this.src);
      return Promise.resolve();
    };
  });
  const credit = page.locator("#accent-credit");
  const west = page.locator('.accent-place[data-place="west"]');
  const coast = page.locator('.accent-place[data-place="coast"]');
  await expect(credit).toBeHidden();

  await west.click();
  await expect(west).toHaveClass(/is-sounding/);
  await expect(credit).toContainText("Three caws recorded in");
  await expect(credit).toContainText("The average here is");
  await expect(credit.locator('a[href^="https://xeno-canto.org/"]')).toHaveText(/^XC\d+$/);
  await expect(credit.locator('a[href^="https://creativecommons.org/licenses/"]')).toBeVisible();

  await coast.click();
  await expect(coast).toHaveClass(/is-sounding/);
  await expect(west).not.toHaveClass(/is-sounding/);
  await expect(credit).toContainText("picked for how rough they are");
  await expect(credit).not.toContainText("Hz");

  await credit.getByRole("button", { name: "Play again" }).click();
  await coast.click();
  await expect(coast).not.toHaveClass(/is-sounding/);
  await expect(credit).toBeHidden();

  const played = await page.evaluate(() => (window as unknown as { played: string[] }).played);
  expect(played.map((src) => src.replace(/^.*\/([a-z]+)(-[\w-]+)?\.mp3$/, "$1"))).toEqual(["west", "coast", "coast"]);
});

test("every place's clip is served and credited in the table", async ({ page, request }) => {
  await page.goto("/accents.html");
  await page.locator("#accent-map-toggle").click();
  const rows = page.locator("#accent-map-table table").first().locator("tbody tr");
  await expect(rows).toHaveCount(6);
  for (const row of await rows.all()) await expect(row.locator('a[href^="https://xeno-canto.org/"]')).toHaveCount(1);
  for (const key of ["west", "coast", "florida", "northeast", "appalachia", "east"]) {
    const src = await page.evaluate(
      (k) => new URL(`./src/assets/accents/${k}.mp3`, document.baseURI).href,
      key,
    );
    const answer = await request.get(src);
    expect(answer.ok(), key).toBeTruthy();
  }
});

test("the findings page lists every finding under how hard it has been checked", async ({ page }) => {
  await page.goto("/findings.html");
  const tiers = page.locator("#finding-board .finding-tier");
  await expect(tiers.getByRole("heading")).toHaveText(["Holds up", "Leads", "Hints"]);
  await expect(tiers.nth(0).locator(".finding-row")).toHaveCount(2);
  await expect(page.locator("#finding-board .finding-row")).toHaveCount(23);
  await expect(page.locator("main")).not.toContainText("{{");
  for (const link of await page.locator("#finding-board .finding-name").all()) {
    const target = (await link.getAttribute("href"))!;
    await expect(page.locator(target), target).toHaveCount(1);
  }
  for (const row of await page.locator("#finding-board .finding-row").all()) {
    const expLinks = row.locator('a.finding-exp[href^="https://github.com/benfaerber/crowgpt/tree/master/experiments/"]');
    expect(await expLinks.count()).toBeGreaterThan(0);
  }
  await expect(page.locator('#holds a[href="./accents.html"]')).toBeVisible();
});

test("pressing a kind on the findings board lights only its findings", async ({ page }) => {
  await page.goto("/findings.html");
  const kinds = page.locator("#finding-kinds button");
  await expect(kinds).toHaveCount(5);
  const rhythm = kinds.filter({ hasText: "Rhythm" });
  const lit = page.locator("#finding-board .finding-row.is-lit");
  const dim = page.locator("#finding-board .finding-row.is-dim");

  await rhythm.click();
  await expect(rhythm).toHaveAttribute("aria-pressed", "true");
  await expect(lit).toHaveCount(4);
  await expect(dim).toHaveCount(19);
  await expect(lit.locator(".finding-kind")).toHaveText(["Rhythm", "Rhythm", "Rhythm", "Rhythm"]);

  await kinds.filter({ hasText: "Whose voice" }).click();
  await expect(rhythm).toHaveAttribute("aria-pressed", "false");
  await expect(lit).toHaveCount(3);

  await kinds.filter({ hasText: "Whose voice" }).click();
  await page.mouse.move(0, 0);
  await expect(lit).toHaveCount(0);
  await expect(dim).toHaveCount(0);
});

test("the run of caws is drawn to one clock and the recorded run plays", async ({ page }) => {
  await page.goto("/findings.html");
  await page.evaluate(() => {
    const played: string[] = [];
    (window as unknown as { played: string[] }).played = played;
    HTMLMediaElement.prototype.play = function () {
      played.push(this.src);
      this.dispatchEvent(new Event("play"));
      return Promise.resolve();
    };
  });
  const tracks = page.locator("#finding-run-tracks .run-track");
  await expect(tracks).toHaveCount(3);
  await expect(tracks.nth(0).locator(".run-caw")).toHaveCount(6);
  await expect(tracks.nth(0).locator(".run-gap")).toHaveText(["469", "494", "523", "544", "560"]);
  await expect(tracks.nth(2).locator(".run-caw")).toHaveCount(7);

  const places = await tracks.nth(0).locator(".run-caw").evaluateAll((caws) => caws.map((caw) => parseFloat((caw as HTMLElement).style.left)));
  const rings = await tracks.nth(0).locator(".run-ring").evaluateAll((all) => all.map((ring) => parseFloat((ring as HTMLElement).style.left)));
  expect(places.slice(0, 2)).toEqual(rings.slice(0, 2));
  for (let k = 2; k < places.length; k++) expect(places[k], `caw ${k + 1} falls behind an even pace`).toBeGreaterThan(rings[k]);

  const play = tracks.nth(2).getByRole("button", { name: "Play" });
  await play.click();
  await expect(tracks.nth(2)).toHaveClass(/is-playing/);
  const played = await page.evaluate(() => (window as unknown as { played: string[] }).played);
  expect(played).toHaveLength(1);
  expect(played[0]).toMatch(/call(-[\w-]+)?\.mp3$/);

  await page.locator("#finding-run-toggle").click();
  await expect(page.locator("#finding-run-table tbody tr")).toHaveCount(3);
});
