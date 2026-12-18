// Exercise only the generated file, with networking disabled.
const { firefox } = require("../../promo/node_modules/playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const dir = path.join(process.env.DATA_DIR || path.resolve(__dirname, "../../data"),
  "experiments", path.basename(__dirname));

async function exercise(page) {
  const errors=[];
  page.on("pageerror", e=>errors.push(String(e)));
  page.on("request", req=>{ if (!/^(file|data):/.test(req.url())) errors.push("External request"); });
  page.setDefaultTimeout(6000);
  await page.goto(pathToFileURL(path.join(dir,"index.html")).href);
  const id = key=>page.locator("#"+key);
  const waitForAudio = ()=>page.waitForFunction(()=>{
    const a=document.getElementById("player"), img=document.getElementById("plot");
    return img.naturalWidth===760 && a.readyState>=2 && a.duration>0 && a.duration<4;
  });
  // Decode and play with no host audio device. The page itself is unmuted.
  await id("player").evaluate(a=>{a.muted=true;});
  await waitForAudio();
  await page.screenshot({path:path.join(dir,"desktop.png"),fullPage:true});
  const dates=await id("omit").locator("option").evaluateAll(t=>t.map(o=>o.value));
  assert.equal(dates.length,29);
  const report=await id("tests").textContent();
  assert.match(report,/166 of 291 flagged/);
  if (report.includes("Additional dates")) {
    assert.match(report,/90 of the 136 flags involved unreviewed time/);
    assert.match(report,/41 of 62 marked overlaps/);
    if (report.includes("top quarter")) assert.match(report,/16 of 16 overlaps across 6 dates/);
  }
  assert.equal(await id("birds").locator("button").count(),22);
  assert.deepEqual(await id("birds").locator(".miss").evaluateAll(e=>e.map(a=>a.parentElement.innerText.slice(1).trim())),
    ["Feisty","Merlin","Leo"]);
  for (const [rule,count] of Object.entries({individual:13, groups:12,combined:14,later:8})) {
    await page.locator('[data-rule="'+rule+'"]').click();
    assert.equal(await id("wins").textContent(),count+" / 16");
    // Every selection is also checked against precomputed Python ranks.
    await page.evaluate(days=>{
      const menu=document.getElementById("omit");
      for (const d of days) {
        menu.value=d;
        menu.dispatchEvent(new Event("change"));
      }
    },dates);
    console.log(rule,await id("wins").textContent(),"without",dates.at(-1));
    await id("omit").selectOption("");
  }
  assert.deepEqual(errors,[]);
  await page.locator('[data-rule="individual"]').click();
  const birds=await page.locator("#birds button").evaluateAll(v=>v.map(a=>[a.id,a.getAttribute("aria-label").split(" · ")[0]]));
  for (const [key,name] of birds) {
    await id(key).click();
    assert.equal(await id("focal").textContent(),name);
    const large=key.startsWith("bird-0-");
    assert.equal(await id("rest").isVisible(),large);
    if (large) await id("rest").click();
    assert.equal(await id("chart").locator('[role="listitem"]').count(),large?14:6);
    const scores=await id("chart").locator(".metric").allTextContents();
    assert(scores.map(Number).every((v,i,a)=>v>=0 && (!i || v<=a[i-1])));
    if (large) await id("rest").click();
  }
  for (const [i,bird] of ["Gigi","Leo","Kafka","Bashir","Bussell"].entries()) {
    await id("examples").locator("button").nth(i).click();
    await waitForAudio();
    assert.equal(await id("bands").locator("i").count(),[4,4,3,1,1][i]);
    assert.equal(await id("guess").locator(".miss").count(),[0,0,1,0,2][i]);
    const speed=i%2 ? "0.5":"1";
    await id("speed").selectOption(speed);
    await id("play").click();
    await page.waitForFunction(()=>{const p=document.querySelector("audio"); return !p.paused && p.currentTime>.03;});
    assert.equal(await id("player").evaluate(p=>p.playbackRate),Number(speed));
    await id("play").click();
    await id("seek").press("Home");
    await id("seek").press("ArrowRight");
    assert(await id("player").evaluate(p=>p.paused&&p.currentTime>0));
    const b=await id("seek").boundingBox();
    await id("seek").click({position:{x:b.width/2,y:b.height/2}});
    await page.waitForFunction(()=>{const p=document.querySelector("audio");return Math.abs(p.currentTime/p.duration-.5)<.06;});
    await id("visit").click();
    assert.equal(await id("focal").textContent(),bird);
  }
  await id("examples").locator("button").first().click();
  await waitForAudio();
  await id("visit").click();
  for (const width of [1050,921,750,475,390,320]) {
    await page.setViewportSize({width,height:844});
    await page.emulateMedia({colorScheme:width===390?"dark":"light"});
    await page.evaluate(()=>window.scrollTo(0,0));
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"Overflow at "+width);
    if (width===390 || width===750) await page.screenshot({path:path.join(dir,"mobile-"+width+".png"),fullPage:true});
  }
  assert.deepEqual(errors,[]);
  console.log("Offline ranks, dates, media, controls and display checks passed.");
}

(async ()=>{
  const browser=await firefox.launch({headless:true});
  try {await exercise(await browser.newPage({viewport:{width:1300,height:940},offline:true,colorScheme:"light"}));}
  finally {await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
