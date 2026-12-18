import { test, expect } from "@playwright/test";

test("the front page leads to each long read, and each page has its section", async ({ page }) => {
  await page.goto("/");
  for (const [href, id] of [["./crows.html", "poe"], ["./app.html", "app"], ["./cawscout.html", "cawscout"], ["./cawdex.html", "cawdex"], ["./accents.html", "accents"]]) {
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
  await expect(page.locator(".accent-hex").first()).toBeVisible();
  await page.locator(".accent-hex").first().hover();
  await expect(page.locator(".accent-tip")).toContainText("Hz");
  await expect(page.locator(".range-row[data-tone]")).toHaveCount(6);
  await page.locator("#accent-ranges-toggle").click();
  await expect(page.locator("#accent-ranges-table tbody tr")).toHaveCount(6);
});

test("pressing a place on the accents map lights only its hexagons", async ({ page }) => {
  await page.goto("/accents.html");
  await expect(page.locator(".accent-place")).toHaveCount(6);
  const florida = page.locator('.accent-place[data-place="florida"]');
  await florida.click();
  await page.mouse.move(0, 0);
  await expect(florida).toHaveAttribute("aria-pressed", "true");
  const lit = await page.locator(".accent-hex:not(.is-dim)").count();
  expect(lit).toBeGreaterThan(0);
  expect(lit).toBeLessThan(await page.locator(".accent-hex").count());
  await florida.click();
  await page.mouse.move(0, 0);
  await expect(page.locator(".accent-hex.is-dim")).toHaveCount(0);
});

test("the accents map switches between pitch and roughness", async ({ page }) => {
  await page.goto("/accents.html");
  const pitch = page.locator('.accent-layer[data-layer="pitch"]');
  const rough = page.locator('.accent-layer[data-layer="rough"]');
  const coast = page.locator('.accent-place[data-place="coast"]');
  const florida = page.locator('.accent-place[data-place="florida"]');
  const title = page.locator("#accent-sky-title");
  await expect(pitch).toHaveAttribute("aria-pressed", "true");
  await expect(florida).toContainText("Hz");
  const before = await page.locator(".accent-hex").first().getAttribute("style");

  await rough.click();
  await expect(rough).toHaveAttribute("aria-pressed", "true");
  await expect(pitch).toHaveAttribute("aria-pressed", "false");
  await expect(title).toHaveText("How rough crows caw, place by place");
  await expect(coast).toContainText("dB rougher");
  await expect(page.locator(".accent-scale-tick").first()).toContainText("rougher");
  expect(await page.locator(".accent-hex").first().getAttribute("style")).not.toBe(before);

  await pitch.click();
  await expect(title).toHaveText("How high crows caw, place by place");
  await expect(florida).toContainText("Hz");
  expect(await page.locator(".accent-hex").first().getAttribute("style")).toBe(before);
});

test("the pitch layer marks the Northwest coast as not settled, and roughness does not", async ({ page }) => {
  await page.goto("/accents.html");
  const coast = page.locator('.accent-place[data-place="coast"]');
  const striped = page.locator(".accent-hex[mask]");
  await expect(coast).toContainText("pitch not settled");
  await expect(page.locator("#accent-caution")).toContainText("Striped");
  const doubted = await striped.count();
  expect(doubted).toBeGreaterThan(0);
  expect(doubted).toBeLessThan(await page.locator(".accent-hex").count());

  await page.locator('.accent-layer[data-layer="rough"]').click();
  await expect(striped).toHaveCount(0);
  await expect(coast).toContainText("dB rougher");
  await expect(page.locator("#accent-caution")).toContainText("three regions");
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
