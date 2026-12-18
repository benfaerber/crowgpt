// Use the local notebook with network access disabled.
const { firefox } = require("../../promo/node_modules/playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const dir = path.join(process.env.DATA_DIR || path.resolve(__dirname, "../../data"),
  "experiments",path.basename(__dirname));
async function exercise(page) {
  const errors=[];
  page.on("pageerror",e=>errors.push(String(e)));
  page.on("request",req=>{if (!/^(file|data):/.test(req.url())) errors.push("External request");});
  page.setDefaultTimeout(6000);
  const url=pathToFileURL(path.join(dir,"index.html")).href;
  await page.goto(url);
  const id=s=>page.locator("#"+s);
  async function show(s) {
    await page.locator('#volumes a[href="#'+s+'"]').click();
    await id(s).waitFor({state:"visible"});
    assert.equal(await page.locator(".volume:visible").count(),1);
    assert.equal(await page.locator('#volumes [aria-current="page"]').getAttribute("href"),"#"+s);
    await page.evaluate(()=>window.scrollTo(0,0));
  }
  assert.deepEqual(errors,[]);
  assert.equal(await id("wins").textContent(),"13 / 16");
  await page.locator('[data-rule="combined"]').click();
  assert.equal(await id("wins").textContent(),"14 / 16");
  await page.locator(".jump a").nth(1).click();
  await id("player").evaluate(a=>{a.muted=true;});
  await id("play").click();
  await page.waitForFunction(()=>!document.querySelector("#player").paused);
  await show("whales");
  assert(await id("player").evaluate(a=>a.paused));
  assert.equal(await id("wv-case").locator("option").count(),465);
  const wv = await page.evaluate(()=>{
    const result=[];
    document.querySelectorAll("#wv-modes button").forEach(b=>{
      b.click();
      result.push(document.querySelector("#wv-diff").textContent);
      if(document.querySelectorAll("#wv-days rect").length!==13)throw Error("Lost daily results");
    });
    const select=document.querySelector("#wv-case"),first=select.value;
    for(let i=0;i<select.options.length;i++){
      select.value=String(i);
      select.dispatchEvent(new Event("change"));
      const vals=()=>[...document.querySelectorAll("#wv-values td")].map(cell=>cell.textContent);
      const rows=vals();
      if(rows.length!==9 || !document.querySelector("#wv-score circle")) throw Error("Missing timing rows");
      document.querySelectorAll("#wv-order button")[1].click();
      const after=vals();
      if(rows[4]!==after[5] || rows[5]!==after[4] || rows[1]!==after[1] || rows[2]!==after[2])
        throw Error("Incorrect period swap");
    }
    select.value=first;
    select.dispatchEvent(new Event("change"));
    document.querySelector("#wv-modes button").click();
    return result;
  });
  assert.deepEqual(wv,["102 ms","98 ms","4 ms","44 ms"]);
  await id("wv-audio").evaluate(a=>{a.muted=true;});
  await id("wv-play").click();
  await page.waitForFunction(()=>document.querySelector("#wv-audio").currentTime>.15);
  const length=await id("wv-audio").evaluate(a=>a.duration);
  await id("wv-order").locator("button").nth(1).click();
  assert(await id("wv-audio").evaluate(a=>a.paused));
  await id("wv-speed").selectOption("2");
  await id("wv-play").click();
  await page.waitForFunction(()=>document.querySelector("#wv-audio").currentTime>.13);
  assert(Math.abs(length-2*await id("wv-audio").evaluate(a=>a.duration))<.0001);
  await show("jays");
  assert(await id("wv-audio").evaluate(a=>a.paused));
  await show("whales");
  await id("wv-speed").selectOption("1");
  await id("wv-order").locator("button").first().click();
  await show("jays");
  const totals=await page.evaluate(()=>{
    const scores=[];
    for (const m of document.querySelectorAll("#jay-modes button")) {
      m.click();
      scores.push(document.querySelector("#jay-score").textContent);
      for (const node of document.querySelectorAll("#jay-grid button")) {
        node.click();
        if (!document.querySelector("#jay-place").textContent.includes(node.textContent))
          throw Error("Wrong decision in detail");
      }
    }
    return scores;
  });
  assert.deepEqual(totals,["88.5%","85.4%","55.2%","74.0%","45.8%"]);
  await id("jay-modes").locator("button").first().click();
  assert.equal(await id("jay-grid").locator("button").count(),27);
  await id("jay-grid").locator(".miss").first().click();
  await show("magpies");
  for (const [t,counts] of [[8,["10 / 25","6 / 52"]],[60,["18 / 25","36 / 52"]],[180,["18 / 25","40 / 52"]]]) {
    await page.locator('#seconds-preset button[value="'+t+'"]').click();
    assert.equal(await id("seconds").textContent(),t+" s");
    assert.deepEqual((await id("reply-counts").locator("td:nth-child(2)").allTextContents()).slice(0,2),counts);
  }
  await id("deadline").press("Home");
  await id("deadline").press("ArrowRight");
  assert.equal(await id("seconds").textContent(),"2 s");
  await id("seconds-preset").locator("button").first().click();
  const scores=await page.evaluate(()=>{
    const out=[];
    for (const m of document.querySelectorAll("#mount-modes button")) {
      m.click();
      out.push(document.querySelector("#mount-score").textContent);
      document.querySelectorAll("#strata button").forEach(b=>b.click());
    }
    return out;
  });
  assert.deepEqual(scores,["52.9%","67.7%","73.1%","70.6%"]);
  assert.equal(await id("steps").locator("path").count(),2);
  await id("mount-modes").locator("button").nth(2).click();
  await show("bats");
  const batTotals=await page.evaluate(()=>{
    const scores=[];
    const filters=document.querySelector("#bat-filter");
    for (const m of document.querySelectorAll("#bat-rules button")) {
      m.click();
      for (const row of filters.options) {
        filters.value=row.value;
        filters.dispatchEvent(new Event("change"));
        if (!document.querySelectorAll("#bat-scores tbody tr").length) throw Error("Empty bat rows");
        if (filters.value==="1") scores.push([...document.querySelectorAll("#bat-head .number")].map(e=>e.textContent));
      }
    }
    return scores;
  });
  assert.deepEqual(batTotals,[["61.6%","58.4%"],["53.7%","56.4%"],["55.7%","57.2%"],["43.9%","59.2%"]]);
  await id("bat-filter").selectOption("1");
  await id("bat-rules").locator("button").first().click();
  for(const i of [0,1]) {
    await id("bat-samples").locator("button").nth(i).click();
    const audio=page.locator("#bat-clips audio");
    assert.equal(await audio.count(),2);
    for (const j of [0,1]) {
      await audio.nth(j).evaluate(async e=>{e.muted=true;await e.play();});
      assert.equal(await audio.nth(j).evaluate(e=>e.duration),2);
    }
    assert.equal(await audio.first().evaluate(e=>e.paused),true);
  }
  await show("elephants");
  assert((await page.locator("audio").evaluateAll(t=>t.every(a=>a.paused))));
  for(const i of [0,1,2,3,4]){
    await id("quartets").locator("button").nth(i).click();
    assert.equal(await page.locator(".rumble.hit").count(),i===4?4:2);
  }
  await show("rooks");
  assert.equal(await id("wins").textContent(),"14 / 16");
  for (const width of [1280,961,921,791,741,631,521,520,396,390,320]) {
    await page.setViewportSize({width,height:840});
    await page.emulateMedia({colorScheme:width===390?"dark":"light"});
    for (const s of ["jays","magpies","bats","elephants","whales","rooks"]) {
      await show(s);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),s+" overflow at "+width);
      if ([1280,390].includes(width)) await page.screenshot({path:path.join(dir,s+"-"+width+".png"),fullPage:true});
    }
  }
  await page.goto(url+"#magpies");
  await page.reload();
  await id("magpies").waitFor({state:"visible"});
  assert.deepEqual(errors,[]);
  console.log("Offline chapters, playback, site and stratum checks, controls, deep links and display passed.");
}
(async()=>{
  const browser=await firefox.launch({headless:true});
  try {await exercise(await browser.newPage({viewport:{width:1280,height:920},offline:true,colorScheme:"light"}));}
  finally {await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
