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
  await show("finches");
  assert(await id("player").evaluate(a=>a.paused));
  const outcomes=await page.evaluate(()=>{
    const q=s=>document.getElementById("fn-"+s);
    const scores=[];
    for (const rule of q("rules").children) {
      rule.click();
      scores.push(q("hits").textContent);
      for (const b of q("grid").children){
        b.click();
        if (!q("code").textContent.includes(b.textContent.slice(-2))) throw Error("Wrong replay");
        if (!q("scores").querySelector(".strong")) throw Error("Lost decision row");
      }
    }
    q("rules").firstElementChild.click();
    q("grid").firstElementChild.click();
    return scores;
  });
  assert.deepEqual(outcomes,["15 / 15","12 / 15","14 / 15","7 / 15","1 / 15"]);
  assert.equal(await id("fn-advantage").textContent(),"+9.83");
  await id("fn-exclude").locator("button").last().click();
  assert.equal(await id("fn-advantage").textContent(),"+10.08");
  assert.equal(await id("fn-sources").locator("circle").count(),8);
  await id("fn-exclude").locator("button").first().click();
  await id("fn-presets").locator("button").last().click();
  await id("fn-session").selectOption("2");
  assert.equal(await id("fn-found").textContent(),"13 / 15");
  assert.match(await id("fn-window-result").textContent(),/is the recording/);
  assert.equal(await id("fn-chart").locator("rect").count(),40);
  await id("fn-from").selectOption("950");
  assert.equal(await id("fn-bins").locator(".strong").count(),1);
  await id("fn-from").selectOption("50");
  await id("fn-to").selectOption("400");
  assert.equal(await id("fn-bins").locator(".strong").count(),7);
  assert.equal(await id("fn-chart").locator("rect").count(),16);
  await id("fn-presets").locator("button").first().click();
  assert.equal(await id("fn-found").textContent(),"15 / 15");
  await id("fn-session").selectOption("0");
  const diagnostic=await page.evaluate(()=>{
    const q=id=>document.getElementById(id);
    const verify=(x,msg)=>{ if (!x) throw Error(msg); };
    const choose=(box,i)=>{
      box.selectedIndex=i;box.dispatchEvent(new Event("change"));
    };
    let sessions=0,rankings=0;
    for(const row of q("dr-matrix").querySelectorAll("button")){
      row.click();
      const phases=[0,0,0];
      for (let i=0;i<q("dr-pick").length;i++){
        choose(q("dr-pick"),i);
        const pass=q("dr-values").tBodies[0].lastElementChild.textContent.split("Yes").length-1;
        phases[2-pass]++;sessions++;
      }
      const counts=[...row.children].slice(1).map(v=>+v.textContent);
      verify(counts.every((n,i)=>n===phases[i]),"Disagreement about direction count");
    }
    q("dr-matrix").querySelectorAll("button")[1].click();
    choose(q("dr-pick"),2);
    verify(q("dr-result").textContent==="Neither side passed","Lost inconclusive replay");
    for(const [k,rule] of [...q("id-rule").children].entries()){
      rule.click();
      verify(q("id-success").textContent===["70.6%","51.0%"][k],"Wrong rule");
      for (const b of q("id-board").querySelectorAll("button")){
        b.click();rankings++;
        verify(q("id-winner").textContent==="Rank "+b.textContent+" of 21","Wrong profile");
        verify(q("id-reference").length===21,"Missing enrolled bird");
        choose(q("id-reference"),20);
        verify(q("id-shape").querySelectorAll("polyline").length===2,"Missing profile line");
      }
    }
    q("id-rule").firstElementChild.click();
    q("id-board").querySelector("button").click();
    const all=[];
    for(const set of q("aa-set").children){
      set.click();
      const decisions=[0,0,0];
      const summary=[...q("aa-summary").querySelectorAll(".number")].map(t=>t.textContent);
      for(let j=0;j<q("aa-trial").length;j++){
        choose(q("aa-trial"),j);
        const slider=q("aa-position");
        for(let k=1;k<=+slider.max;k++){
          slider.value=k;slider.dispatchEvent(new Event("input"));
          const a=["Correct match","Tied","Swapped names"].indexOf(q("aa-outcome").textContent);
          verify(a>=0 && q("aa-index").textContent.startsWith(k+" / "),"Incomplete decision");
          decisions[a]++;
        }
        verify(q("aa-next").disabled,"Moved past last opening");
        q("aa-back").click();
        verify(+slider.value===slider.max-1,"Back failed");
      }
      all.push({summary,decisions});
    }
    q("aa-set").firstElementChild.click();
    verify(q("aa-back").disabled,"Before first opening");
    return {sessions,rankings,all};
  });
  assert.equal(diagnostic.sessions,118);
  assert.equal(diagnostic.rankings,90);
  assert.deepEqual(diagnostic.all[0],{summary:["13 / 13","12 / 13","60.0%"],decisions:[414,107,286]});
  assert.equal(diagnostic.all[1].summary[2],"44.8%");
  assert.equal(diagnostic.all[1].decisions.reduce((a,b)=>a+b),153);
  await show("marmosets");
  const primates=await page.evaluate(()=>{
    const q=id=>document.getElementById(id);
    const run=(id,outcome)=>[...q(id).children].map(b=>{b.click();return q(outcome).textContent;});
    const values=[...q("pa-groups").children].map(b=>{
      b.click();q("pa-ten").click();const ten=q("pa-diff").textContent;
      q("pa-five").click();
      if(q("pa-all").tBodies[0].rows.length!==20)throw Error("Incomplete response curve");
      return [q("pa-diff").textContent,ten];
    });
    q("pa-groups").firstElementChild.click();
    const gaps=run("sh-clock","sh-diff");q("sh-clock").firstElementChild.click();
    const matches=run("mi-rules","mi-diff");
    q("mi-example").click();
    if(!q("mi-which").textContent.includes("itself"))throw Error("Lost overlapping control");
    q("mi-rules").firstElementChild.click();
    const lines=q("mi-case");
    const cases=lines.length;
    let pairs=0;
    for(let i=0;i<cases;i++) {
      lines.selectedIndex=i;
      lines.dispatchEvent(new Event("change"));
      const matches=q("mi-control");
      pairs+=matches.length;
      matches.selectedIndex=matches.length-1;
      matches.dispatchEvent(new Event("change"));
      if(!q("mi-intervals").querySelector("rect"))throw Error("Missing timeline");
    }
    lines.selectedIndex=9;lines.dispatchEvent(new Event("change"));
    return {values,gaps,matches,cases,pairs};
  });
  assert.deepEqual(primates,{values:[["−7.79","−0.73"],["−4.86","+0.02"],["−2.06","−0.99"],["+0.77","+0.16"]],
    gaps:["−1.17","−6.73","−7.91"],matches:["−0.47","−6.53","+0.82","+1.63"],cases:819,pairs:10117});
  await show("whales");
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
  const names=page.locator("#how-many");
  await names.locator("summary").click();
  assert.match(await names.textContent(),/24 of 50 groups/);
  assert.deepEqual(await names.locator("tbody tr").nth(2).locator("td").allTextContents(),["Add voice scores","120","75"]);
  assert.match(await page.locator("#tests").textContent(),/90 of the 136/);
  assert.equal(await id("wins").textContent(),"14 / 16");
  assert.equal(await id("ex-hit").textContent(),"12 / 18");
  assert.equal(await id("ex-calls").locator("button").count(),18);
  await id("ex-presets").locator("button").last().click();
  assert.equal(await id("ex-hit").textContent(),"18 / 18");
  assert.match(await id("ex-paired").textContent(),/81 of 81/);
  await id("ex-rule").locator("button").last().click();
  assert.equal(await id("ex-hit").textContent(),"10 / 18");
  assert.match(await id("ex-paired").textContent(),/70 of 81/);
  await id("ex-rule").locator("button").first().click();
  await id("ex-player").evaluate(a=>{a.muted=true;});
  await id("ex-speed").selectOption("0.5");
  await id("ex-calls").locator("button").nth(12).click();
  await page.waitForFunction(()=>document.getElementById("ex-now").textContent.includes("Call 13"));
  await page.waitForFunction(()=>document.getElementById("ex-player").paused);
  await id("ex-whole").click();
  await page.waitForFunction(()=>!document.getElementById("ex-player").paused);
  const newAudio=id("bt-audio");
  await newAudio.evaluate(a=>{a.muted=true;});
  await id("bt-slice").evaluate(a=>{a.muted=true;});
  await id("bt-start").click();
  await page.waitForFunction(()=>document.getElementById("bt-audio").currentTime>.1);
  assert(await id("ex-player").evaluate(a=>a.paused));
  assert.equal(await id("bt-list").locator("button").count(),3);
  const voiceRecording=await newAudio.evaluate(a=>a.src);
  await id("bt-layer").locator("button").last().click();
  assert.equal(await id("bt-list").locator("button").count(),5);
  assert.equal(await newAudio.evaluate(a=>a.src),voiceRecording);
  assert.match(await id("bt-model").textContent(),/3 of 5/);
  await id("bt-which").selectOption("broad");
  assert.match(await id("bt-model").textContent(),/5 of 5/);
  await id("bt-case").locator("button").last().click();
  assert.equal(await id("bt-list").locator("button").count(),9);
  assert.match(await id("bt-model").textContent(),/2 of 9/);
  await id("bt-which").selectOption("voice");
  assert.match(await id("bt-model").textContent(),/8 of 9/);
  await id("bt-speed").selectOption(".5");
  await id("bt-list").locator("button").nth(4).click();
  await page.waitForFunction(()=>document.getElementById("bt-slice").ended);
  assert(Math.abs(await id("bt-slice").evaluate(a=>a.duration)-.13344)<.0001);
  await id("bt-start").click();
  await page.waitForFunction(()=>!document.getElementById("bt-audio").paused);
  await show("crows");
  assert(await newAudio.evaluate(a=>a.paused));
  const counts=await page.evaluate(()=>{
    const q=k=>document.getElementById(k),result=[];
    for(let m=1;m<8;m++){
      q("cr-reset").click();
      [...q("cr-birds").children].forEach((z,i)=>{if(!(m&(1<<i)))z.click();});
      result.push(parseInt(q("cr-score").textContent));
      for(const trial of q("cr-board").querySelectorAll("button")){
        trial.click();
        const row=q("cr-counts").tBodies[0].rows[3];
        const net=+row.cells[2].textContent-(+row.cells[1].textContent);
        if(parseInt(trial.textContent.slice(1).replace("−","-"))!==net) throw Error("Crow day mismatch");
      }
    }
    q("cr-reset").click();
    return result;
  });
  assert.deepEqual(counts,[8,7,9,8,10,8,11]);
  assert.equal(await id("ra-count").textContent(),"5 / 8");
  await id("ra-limit").fill("100");
  assert.equal(await id("ra-count").textContent(),"8 / 8");
  await id("ra-limit").fill("500");
  assert.equal(await id("ra-count").textContent(),"2 / 8");
  await id("ra-limit").fill("200");
  await id("ra-ratios").locator("button").last().click();
  assert.match(await id("ra-pair").textContent(),/Pair 6/);
  for (const width of [1280,961,921,791,741,631,521,520,396,390,320]) {
    await page.setViewportSize({width,height:840});
    await page.emulateMedia({colorScheme:width===390?"dark":"light"});
    for (const s of ["jays","magpies","bats","elephants","whales","marmosets","finches","crows","rooks"]) {
      await show(s);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),s+" overflow at "+width);
      if(s==="marmosets"){
        assert(await page.evaluate(()=>["mi-intervals","pa-curve"].every(id=>{
          const plot=document.getElementById(id),b=plot.getBoundingClientRect();
          return [...plot.querySelectorAll("text")].every(t=>{
            const x=t.getBoundingClientRect();
            return x.left>=b.left-1 && x.right<=b.right+1;
          });
        })),"Primate plot width at "+width);
      }
      if (s==="finches"){
        await id("fn-bins").evaluate(t=>t.parentElement.open=true);
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"Bin table overflow at "+width);
        assert(await page.evaluate(()=>["fn-chart","fn-sources","aa-distributions","id-shape"].every(id=>{
          const plot=document.getElementById(id),b=plot.getBoundingClientRect();
          return [...plot.querySelectorAll("text")].every(t=>{
            const x=t.getBoundingClientRect();
            return x.left>=b.left-1 && x.right<=b.right+1;
          });
        })),"Plot width at "+width);
        await id("fn-bins").evaluate(t=>t.parentElement.open=false);
      }
      if ([1280,390].includes(width)) await page.screenshot({path:path.join(dir,s+"-"+width+".png"),fullPage:true});
    }
  }
  await page.goto(url+"#finches");
  await page.reload();
  await id("finches").waitFor({state:"visible"});
  assert.equal(await id("fn-hits").textContent(),"15 / 15");
  await page.goto(url+"#same-phase");
  await page.reload();
  await id("marmosets").waitFor({state:"visible"});
  assert.equal(await id("mi-case").locator("option").count(),819);
  await page.goto(url+"#absence");
  await page.reload();
  await id("crows").waitFor({state:"visible"});
  assert.equal(await id("cr-score").textContent(),"11 / 11");
  await page.goto(url+"#exchange");
  await page.reload();
  await id("rooks").waitFor({state:"visible"});
  assert.equal(await id("ex-hit").textContent(),"12 / 18");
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
