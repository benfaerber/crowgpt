// Browser checks also run on synthetic sizes with no source archive.
const assert=require("node:assert/strict");
const path=require("node:path");
const fs=require("node:fs");
const {pathToFileURL}=require("node:url");
const {firefox}=require("../../promo/node_modules/playwright");
const calendar=require("./order.js");
const study=require("../0477-the-erased-calendar/results.json");
const margins=require("../0484-which-links-to-trust/results.json");
const notes=path.join(process.env.DATA_DIR||path.resolve(__dirname,"../../data"),"experiments",path.basename(__dirname),"index.html");
const url=pathToFileURL(notes).href;
const {rows}=JSON.parse(fs.readFileSync(notes,"utf-8").split('<script type="application/json" id="study">')[1].split("</script>")[0]);

function checkSolver(){
  for(const [i,r] of rows.entries()){
    const ref=margins.rows[i];
    const actual=calendar.solve(r.rates);
    const key=r.key;
    assert.deepEqual(actual.order.map(t=>1+key.indexOf(t)),ref.sequence);
    assert.ok(Math.abs(actual.score-ref.score)<1.e-10);
    assert.ok(!actual.tied);
    actual.alternatives.forEach((a,j)=>{
      assert.deepEqual(a.order.map(v=>actual.order.indexOf(v)),ref.orders[j]);
      assert.ok(Math.abs(a.margin-ref.dif[j])<1.e-10);
    });
    for(const mode of ["symmetric","previous"]){
      const x=mode==="previous"?r.rates:r.rates.map((s,k)=>s.map((v,j)=>j===k?null:(v+r.rates[j][k])/2));
      const z=calendar.solve(x,mode==="previous"?0:.5);
      const record=study[mode].by_listener[i];
      assert.deepEqual(z.order.map(t=>1+key.indexOf(t)),record.sequence);
      assert.ok(Math.abs(z.score-record.best)<1.e-10);
    }
  }
}

async function exercise(page){
  const id=s=>page.locator("#"+s);
  const errors=[];
  page.on("pageerror",e=>errors.push(String(e)));
  page.on("request",r=>{if(r.url()!==url) errors.push(r.url());});
  page.setDefaultTimeout(9000);
  await page.goto(url);
  assert.deepEqual(errors,[]);
  assert.equal(await id("mode-total").textContent(),"79 / 119");
  assert.equal(await id("solution").textContent(),"A → B → C");
  assert.match(await id("why").textContent(),/58 of 61/);
  assert.match(await id("cell-title").textContent(),/Target H · Heard A/);
  await id("reverse").click();
  assert.match(await id("cell-title").textContent(),/Target A · Heard H/);
  await id("follow").click();
  await page.locator('#grid button[aria-pressed="true"]').focus();
  await page.keyboard.press("ArrowRight");
  assert.equal(await id("cell-title").textContent(),"Target H · Heard F");
  await page.keyboard.press("ArrowLeft");
  assert.equal(await id("cell-title").textContent(),"Target H · Heard A");
  await page.locator("#pick button").last().click();
  assert.match(await id("why-title").textContent(),/wrong/);
  await page.locator("#pick button").nth(1).click();
  assert.match(await id("position").textContent(),/Rank 10 of 10/);
  await id("hard").click();
  assert.match(await id("bird-title").textContent(),/11 · 2 of 10/);
  assert.match(await id("why-title").textContent(),/C → K was right/);
  await id("load").click();
  assert.equal(await id("solution").textContent(),"B → C → K → E → F → J → G → A → I → D → H");
  await id("input").fill("0,0.2\n99,0");
  await id("solve").click();
  assert.match(await id("error").textContent(),/row 2, column 1/);
  await id("input").fill("0,0.2\n0.2,0");
  await id("solve").click();
  assert.match(await id("solve-note").textContent(),/Several orders tie/);
  await id("example").click();
  assert.equal(await id("error").textContent(),"");
  for(const [mode,n] of Object.entries({previous:67,symmetric:20,adjusted:20,primary:79})){
    await id("model").selectOption(mode);
    assert.equal(await id("mode-total").textContent(),n+" / 119");
    const failures=await page.evaluate(()=>{
      const q=s=>document.getElementById(s);
      const issues=[];
      for(const b of q("birds").children){
        b.click();
        const selected=()=>q("grid").querySelector('[aria-pressed="true"]');
        for(const t of q("sort").children) t.click();
        for(const r of q("margins").children){
          r.click();
          const title=r.firstElementChild.textContent;
          const [a,b]=title.split(" → ");
          if(q("cell-title").textContent!=="Target "+b+" · Heard "+a) issues.push(title);
          if(!q("why-title").textContent.startsWith(title)) issues.push("wrong link");
          if(!selected()) issues.push("lost selection");
          if(!q("comparison").textContent.includes("without "+title)) issues.push("bad alternative");
        }
      }
      return issues;
    });
    assert.deepEqual(failures,[]);
  }
  await page.locator("#comparisons button").nth(2).click();
  assert.equal(await id("model").inputValue(),"previous");
  await page.locator("#comparisons button").first().click();
  await page.locator("#birds button").first().click();
  assert(await page.locator("#pick button").last().isDisabled());
  await id("load").click();
  for (const width of [1440,1120,931,800,741,740,541,475,390,360,320]){
    await page.emulateMedia({colorScheme:width>=740?"light":"dark"});
    await page.setViewportSize({width,height:860});
    const layout=await page.evaluate(()=>{
      const wide=document.documentElement.scrollWidth>innerWidth;
      const broken=Array.from(document.querySelectorAll(".run b,.run i,#grid button,.tiny,button,.chain,.row")).filter(b=>
        b.scrollWidth>b.clientWidth+1 || b.getBoundingClientRect().right>innerWidth+1);
      return [wide,...broken.map(b=>b.outerHTML.slice(0,75))];
    });
    assert.deepEqual(layout,[false],"Layout at "+width+" px "+JSON.stringify(layout));
  }
  assert.deepEqual(errors,[]);
}

(async()=>{
  checkSolver();
  const browser=await firefox.launch({headless:true});
  try{
    await exercise(await browser.newPage({offline:true,viewport:{width:1120,height:900}}));
    console.log("12 original orders, 119 alternatives, 476 link selections, 4 methods, 11 widths and CSV tests passed.");
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
