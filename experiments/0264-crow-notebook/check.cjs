// Run against the project-local generated HTML. No credentials or network.
const { firefox } = require("../../promo/node_modules/playwright");
const { strict: assert } = require("node:assert");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const dir = path.join(process.env.DATA_DIR || path.resolve(__dirname, "../../data"),"experiments",path.basename(__dirname));

(async () => {
 const browser = await firefox.launch({headless:true});
 try {
 const page = await browser.newPage({viewport:{width:1300,height:910},offline:true});
 const errors=[];
 page.on("pageerror", (err)=>errors.push(String(err)));
 page.on("request",(request)=>{if(!/^(data|file|blob):/.test(request.url()))errors.push("Nonlocal request")});
 await page.goto(pathToFileURL(path.join(dir,"index.html")).toString());
 await page.waitForSelector("#examples article");
 assert.equal(await page.locator("#choices button").count(),5);
 const ready = ()=>page.waitForFunction(()=>[...document.querySelectorAll("video,audio")].every(x=>x.readyState>=2&&Number.isFinite(x.duration)&&Math.abs(x.duration-1.65)<.08&&x.currentTime>.79));
 await ready();
 await page.screenshot({path:path.join(dir,"desktop.png"), fullPage:true});
 for(let i=0;i<5;i++){
  await page.locator("#choices button").nth(i).click();
  await ready();
  const players=page.locator("video,audio");
  assert.equal(await players.count(),2);
  assert.equal(await page.locator("img").evaluateAll(v=>v.every(x=>x.naturalWidth===661)),true);
  await page.locator(".scene button").first().click();
  await page.waitForFunction(()=>{const a=document.querySelector("audio,video");return !a.paused&&a.currentTime>.05&&a.currentTime<.76});
  await page.locator(".scene button").last().click();
  await page.waitForFunction(()=>{const [a,b]=document.querySelectorAll("audio,video");return a.paused&&!b.paused});
  await page.locator(".scene button").last().click();
  assert(await players.nth(1).evaluate(x=>x.paused));
  const plot=page.locator(".spectrogram").first();
  const box=await plot.boundingBox();
  await plot.click({position:{x:box.width*.6,y:box.height/2}});
  await page.waitForFunction(()=>{const a=document.querySelector("audio,video");return !a.paused&&a.currentTime>.9&&a.currentTime<1.55});
  await page.locator(".scene button").first().click();
  console.log("Verified",i,await page.locator("#title").innerText());
 }
 await page.locator("#choices button").first().click();
 await ready();
 await page.locator("#rate").selectOption("0.5");
 assert.equal(await page.locator("video").first().evaluate(x=>x.playbackRate),.5);
 await page.locator("#bands").uncheck();
 assert(await page.locator("canvas").first().evaluate(x=>!x.getContext("2d").getImageData(0,0,x.width,x.height).data.some(v=>v>0)));
 await page.locator("#bands").check();
 assert(await page.locator("canvas").first().evaluate(x=>x.getContext("2d").getImageData(0,0,x.width,x.height).data.some(v=>v>0)));
 await page.setViewportSize({width:390,height:844});
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await page.evaluate(()=>window.scrollTo(0,0));
 await page.screenshot({path:path.join(dir,"mobile.png"),fullPage:true});
 assert.deepEqual(errors,[]);
 console.log("All media and local controls passed.");
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
