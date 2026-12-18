"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const {jay,timing,predator,credits,network,bats,sound,elephants,groups,triples} = JSON.parse($("evidence").textContent);
  const el = (tag,content,name) => {
    const node = document.createElement(tag);
    if (content !== undefined) node.textContent = content;
    if (name) node.className = name;
    return node;
  };
  const assert = (ok) => { if (!ok) throw Error("Mismatch with checked results"); };
  const mean = a => a.reduce((sum,x)=>sum+x,0)/a.length;
  const pct = v => (100*v).toFixed(1)+"%";
  const decimal = v => (+v.toFixed(4)).toString();
  const result = d => Math.abs(d)<1e-12 ? .5 : d>0 ? 1 : 0;
  const word = v => v===1 ? "✓ Win" : v===0 ? "× Loss" : "– Tie";
  const shade = v => v===1 ? "hit" : v===0 ? "miss" : "";
  function mark(container,active) {
    for (const [i,b] of container.querySelectorAll("button").entries())
      b.setAttribute("aria-pressed",String(i===active));
  }
  function menu(container,items,fn,initial=0) {
    function choose(i) {
      mark(container,i);
      fn(i);
    }
    for (const [i,label] of items.entries()) {
      const node=el("button",label);
      node.onclick=()=>choose(i);
      container.append(node);
    }
    choose(initial);
  }
  function row(table,items,style) {
    const tr=el("tr",undefined,style);
    tr.append(...items.map(v=>el("td",v)));
    table.append(tr);
  }
  const birds=["Northern goshawk","Northern pygmy owl","Sharp-shinned hawk"];
  const calls=["Wah during","Wek during","Wah after","Wek after"];
  const site=(i)=>"Site "+(jay.sites[i]+1)+(i===0?"a":i===1?"b":"");
  let mode=0,cell=0;
  function jayGap(i,j,m) {
    const a=jay.totals[i][j], b=jay.totals[i][3];
    return m===0 ? jay.beta.reduce((v,w,h)=>v+w*(Math.log1p(a[h])-Math.log1p(b[h])),0)
        : a[m-1]-b[m-1];
  }
  function inspectJay() {
    mark($("jay-grid"),cell);
    const i=Math.floor(cell/3),j=cell%3,d=jayGap(i,j,mode),win=result(d);
    $("jay-place").textContent=site(i)+"   /   "+word(win);
    $("jay-bird").textContent=birds[j];
    $("jay-verdict").textContent=win===.5 ? "Both presentations received the same score."
        : "The "+(win===1?"raptor":"control")+" response scored higher.";
    const body=$("jay-table").tBodies[0];
    body.replaceChildren();
    calls.forEach((x,h)=>row(body,[x,decimal(jay.totals[i][j][h]),decimal(jay.totals[i][3][h])],
      mode===0 ? "" : mode===h+1 ? "strong" : "dim"));
    $("jay-contribution").textContent=(mode===0?"Difference in model score":"Difference in "+calls[mode-1].toLowerCase())+
      " (raptor minus control) "+(win===1?"+":"")+decimal(d)+(mode===0?". The score is a weighted sum, so the difference is in model units.":".");
  }
  const grid=$("jay-grid");
  grid.append(el("b"),...["Goshawk","Pygmy owl","Sharp-shin"].map(x=>el("span",x,"small")));
  for (const [i] of jay.totals.entries()) {
    grid.append(el("b",site(i)));
    for (const [j] of birds.entries()) {
      const button=el("button");
      button.onclick=()=>{cell=3*i+j; inspectJay();};
      button.setAttribute("aria-controls","jay-focus");
      grid.append(button);
    }
  }
  function jayMode(m) {
    mode=m;
    const test=jay.modes[m];
    const groups=new Map(),counts=[0,0,0];
    for (const [k,node] of grid.querySelectorAll("button").entries()) {
      const i=Math.floor(k/3),j=k%3;
      const v=result(jayGap(i,j,m));
      assert(v===test.outcomes[i][j]);
      const group=jay.sites[i];
      if (!groups.has(group)) groups.set(group,[]);
      groups.get(group).push(v);
      counts[v*2]++;
      node.className=shade(v);
      node.textContent=word(v);
      node.setAttribute("aria-label",site(i)+" · "+birds[j]+" · "+word(v));
    }
    const score=mean([...groups.values()].map(mean));
    assert(Math.abs(score-test.mean)<1e-10);
    $("jay-rule").textContent=m===0 ?
      "The trained rule uses four measurements of the jay response. A win means the visible raptor drew a higher score than the control bird in that set." :
      "Use only "+calls[m-1].toLowerCase()+" the presentation. A win means that the raptor drew a higher reported total. Every tie counts half.";
    $("jay-score").textContent=pct(score);
    $("jay-counts").textContent=counts[2]+" wins  ·  "+counts[0]+" losses  ·  "+counts[1]+(counts[1]===1?" tie":" ties")+" in 27 comparisons";
    inspectJay();
  }
  menu($("jay-modes"),["Trained rule",...calls],jayMode);

  const combined={denominator:timing[1].denominator+timing[2].denominator,
    times:[...timing[1].times,...timing[2].times].sort((a,b)=>a-b)};
  const early=(g,t)=>g.times.filter(a=>a<=t).length;
  function graph() {
    const svg=$("steps"),width=svg.clientWidth,height=260;
    if (width<120) return;
    svg.setAttribute("height",height);
    svg.replaceChildren();
    const x=t=>44+t/180*(width-60),y=p=>height-34-p*(height-50);
    const marker=+$("deadline").value;
    function draw(tag,attrs,content) {
      const node=document.createElementNS("http://www.w3.org/2000/svg",tag);
      for(const [key,v] of Object.entries(attrs)) node.setAttribute(key,v);
      if (content!==undefined) node.textContent=content;
      svg.append(node);
    }
    draw("rect",{x:x(0),y:y(1),width:x(60)-x(0),height:y(0)-y(1),fill:"var(--wash)"});
    for (const rate of [0,.25,.5,.75,1]) {
      draw("line",{x1:x(0),x2:x(180),y1:y(rate),y2:y(rate),stroke:"var(--line)"});
      draw("text",{x:37,y:y(rate)+4,fill:"currentColor","text-anchor":"end"},Math.round(100*rate)+"%");
    }
    for (const t of [0,60,120,180]) {
      draw("text",{x:x(t),y:height-10,fill:"currentColor","text-anchor":t===180?"end":"middle"},t+" s");
    }
    draw("text",{x:x(30),y:y(.91),fill:"currentColor","text-anchor":"middle"},"Playback");
    draw("line",{x1:x(marker),x2:x(marker),y1:y(1),y2:y(0),stroke:"var(--ink)","stroke-width":1.4});
    for (const [i,g] of [timing[0],combined].entries()) {
      let path="M"+x(0)+" "+y(0);
      for (const [k,time] of g.times.entries()) path+="H"+x(time)+"V"+y((k+1)/g.denominator);
      path+="H"+x(180);
      const color=i?"var(--miss)":"var(--mate)";
      draw("path",{d:path,"stroke-width":2.7,fill:"none",stroke:color,"stroke-dasharray":i?"6 3":"none"});
      draw("circle",{cx:x(marker),cy:y(early(g,marker)/g.denominator),r:5,fill:color,stroke:"var(--panel)","stroke-width":1.5});
    }
  }
  function updateTime() {
    const t=+$("deadline").value;
    $("seconds").textContent=t+" s";
    $("reply-label").textContent="By second "+t;
    $("deadline").setAttribute("aria-valuetext",t+(t===1?" second":" seconds"));
    for (const b of $("seconds-preset").children) b.setAttribute("aria-pressed",String(+b.value===t));
    const [a,b,c]=timing,table=$("reply-counts").tBodies[0];
    table.replaceChildren();
    for(const [i,g] of [a,combined,b,c].entries()) {
      const wins=early(g,t);
      row(table,[["Long A","Short B + C","Short B","Short C"][i],wins+" / "+g.denominator,pct(wins/g.denominator)],i>=2?"dim":"");
    }
    const gap=100*(early(a,t)/a.denominator-early(combined,t)/combined.denominator);
    $("reply-gap").textContent=Math.abs(gap)<.05?"Equal rates":(gap>0?"Long":"Short")+" ahead by "+Math.abs(gap).toFixed(1)+" points";
    graph();
  }
  $("deadline").oninput=updateTime;
  for (const b of $("seconds-preset").children) b.onclick=()=>{$("deadline").value=b.value;updateTime();};
  new ResizeObserver(graph).observe($("steps"));
  updateTime();

  const opponents=[["Hawk","Pigeon"],["Ground","Pigeon"],["Ground","Hawk"],["Ground","Hawk"]];
  function compare(g) {
    const results=g.a.flatMap(a=>g.b.map(b=>result(a-b)));
    return {n:results.length,wins:results.filter(v=>v===1).length,ties:results.filter(v=>v===.5).length,rate:mean(results)};
  }
  function inspectMount(mode,index) {
    const g=predator[mode].cells[index],stats=compare(g);
    mark($("strata"),index);
    $("stratum").textContent=g.season+"    /    "+g.party;
    $("mount-title").textContent=mode===2?"Mean clear call length":"Number of chatters";
    $("mount-wins").textContent=opponents[mode][0]+" ranked higher in "+stats.wins+" of "+stats.n+" comparisons, with "+stats.ties+(stats.ties===1?" tie.":" ties.");
    $("mount-measures").replaceChildren();
    for (const [k,values] of [g.a,g.b].entries()) {
      const block=el("div"),ms=mode===2;
      block.append(el("h4",opponents[mode][k]+(ms?" · ms":"")),el("p",values.map(v=>ms?Math.round(v*1000):v).join(" · ")));
      $("mount-measures").append(block);
    }
  }
  function mounts(m) {
    const data=predator[m],byYear=new Map(),box=$("strata");
    box.replaceChildren();
    let n=0;
    for (const [i,g] of data.cells.entries()) {
      const s=compare(g);
      assert(Math.abs(s.rate-g.rate)<1e-10);
      n+=s.n;
      if (!byYear.has(g.season)) byYear.set(g.season,[]);
      byYear.get(g.season).push(s.rate);
      const button=el("button",undefined,s.rate<.5?"miss":"");
      const track=el("span",undefined,"track"),bar=el("b");
      bar.style.width=pct(g.rate);
      track.append(bar);
      button.append(el("span",g.season+" · "+g.party),track,el("span",pct(g.rate)));
      button.onclick=()=>inspectMount(m,i);
      box.append(button);
    }
    assert(Math.abs(mean([...byYear.values()].map(mean))-data.score)<1e-10 && n===data.comparisons);
    $("mount-score").textContent=pct(data.score);
    $("mount-summary").textContent=n+" comparisons from "+data.n+" trials";
    $("mount-note").textContent=(m<2?"Includes trials with no chatter. ":"Requires at least one clear chatter. ")+
      "Select a row. Bar markers show 50%.";
    inspectMount(m,0);
  }
  menu($("mount-modes"),["Hawk vs pigeon · count","Ground vs pigeon · count","Ground vs hawk · length","Ground vs hawk · count"],mounts,2);


  // Use the same dates for each column within a comparison.
  const section=el("details");
  section.append(el("summary","Can a model find a mate from continuous audio?"));
  const table=el("table");
  const header=table.createTHead().insertRow();
  for (const label of ["Input","Dev.",...(network.fresh?["Extra"]:[])]) header.append(el("th",label));
  const body=table.createTBody();
  for (const [key,label] of Object.entries({reference:"Observer",baseline:"First model",combined:"Combined model",errors:"Errors alone"})) {
    row(body,[label,...Object.values(network).map(s=>s[key]+" / 16")],key==="combined"?"strong":"");
  }
  section.append(table,el("p","Each number counts partnered rooks for which a mate ranked first. The observer counts include separate calls and two-name overlaps. The combined model estimates which links to trust using recordings from the other colony. Both audio models learned voices from the same birds on other dates."),
    el("p","Some mate rankings survive when we keep only links for which the combined model got at least one name wrong or lacked a matching annotation. Nearby individuals and shared errors can mimic a relationship."));
  const howMany=el("details");
  howMany.id="how-many";
  howMany.append(el("summary","Can the model tell how many birds are calling?"),
    el("p","On the additional dates the observer marked "+groups.mixed.n+" groups of two to six birds. For this test the listener gets the interval and knows at least two birds took part. Every name must be right and there can be no extras."));
  const countTable=el("table");
  const h=countTable.createTHead().insertRow();
  for (const caption of ["How many names?","Right count","All names"]) h.append(el("th",caption));
  const cbody=countTable.createTBody();
  for (const [k,name] of Object.entries({two:"Always two", length:"Length and colony",mixed:"Add voice scores",supplied:"Observer gives count"})) {
    const q=groups[k];
    row(cbody,[name,q.size_correct,q.exact],k==="mixed"?"strong":"");
  }
  howMany.append(countTable,el("p","The gain over the length rule missed the planned target. When told there were three birds, a model trained with at most two at a time got all three names in "+triples.exact_count+" of "+triples.events+" groups. It got at least two in "+triples.two_count+". Most of those trios had appeared together on earlier dates."));
  $("tests").after(howMany,section);

  function showAudio(k) {
    const example=sound[k];
    const box=$("bat-clips");
    for (const a of box.querySelectorAll("audio")) a.pause();
    box.replaceChildren();
    for (const [i,voice] of example.calls.entries()) {
      const panel=el("div"),track=el("div",undefined,"pulse-strip");
      track.setAttribute("aria-hidden","true");
      for (const [start,end] of voice.voice) {
        const mark=el("i");
        mark.style.left=start*.4+"%";mark.style.width=(end-start)*.4+"%";
        track.append(mark);
      }
      const play=el("audio"),duration=voice.voice.reduce((n,[a,b])=>n+b-a,0);
      play.controls=true;
      play.preload="metadata";
      play.src=voice.audio;
      play.setAttribute("aria-label","Slowed excerpt addressed to "+voice.receiver);
      panel.append(el("div","Caller "+example.caller+"   /   "+duration.toFixed(1)+" ms detected","eyebrow"),
        el("h3","To bat "+voice.receiver),track,play,
        el("p","The model chose "+example.calls[example.hit?i:1-i].receiver,example.hit?"hit":"miss"));
      box.append(panel);
    }
    $("bat-verdict").textContent="The calls were "+example.gap+" seconds apart. The timing model "+
      (example.hit?"matched both listeners.":"swapped the two listeners.");
  }
  document.addEventListener("play",e=>{
    if (e.target.tagName==="AUDIO") {
      for(const a of document.querySelectorAll("audio")) if(a!==e.target) a.pause();
    }
  },true);
  menu($("bat-samples"),["Correct match","Swapped listeners"],showAudio);

  let batMode=0;
  function showPairs(i) {
    batMode=i;
    const min=+$("bat-filter").value,d=bats[i],rows=d.pairs.filter(p=>p.n>=min);
    const trials=rows.reduce((a,r)=>a+r.n,0);
    const pooled=rows.reduce((a,r)=>a+r.wins+r.ties/2,0)/trials;
    const byPair=mean(rows.map(r=>(r.wins+r.ties/2)/r.n));
    if(min===1) assert(Math.abs(byPair-d.mean)<1e-9 && Math.abs(pooled-d.pooled)<1e-9 && trials===d.n);
    $("bat-description").textContent=[
      "Use the pattern of detected voice within 250 ms. The same five bats appear as callers and listeners.",
      "Compare energy across sound frequencies in the first 250 ms. This was the primary test of the recordings.",
      "Use the total duration of detected voice in the first 250 ms. Learn which listener usually got the longer sound from two other callers.",
      "Switch to two other groups. Give the longer sound to the bat addressed more often by other callers. This test includes other social contexts."
    ][i];
    $("bat-head").replaceChildren();
    for (const [value,text] of [[byPair,rows.length+" listener pairs weighted equally"],[pooled,trials+" comparisons weighted equally"]]) {
      const cell=el("div",undefined,"total");
      cell.append(el("span",pct(value),"number"),el("span",text));
      $("bat-head").append(cell);
    }
    $("bat-foot").textContent="Chance is 50%. A tie adds half a win. The filter changes the displayed averages without retraining the model.";
    const table=$("bat-scores").tBodies[0];
    table.replaceChildren();
    for (const r of rows) {
      assert(Math.abs((r.wins+r.ties/2)/r.n-r.mean)<1e-9);
      const score=el("td"),track=el("span",undefined,"track"),bar=el("b");
      bar.style.width=pct(r.mean);
      track.append(bar);
      score.append(track,el("span",pct(r.mean)));
      const tr=table.insertRow();
      tr.append(el("td",r.pair),el("td",r.wins+r.ties/2),el("td",r.n),score);
      if (r.mean<.5) tr.className="behind";
    }
  }
  menu($("bat-rules"),["Timing","Sound spectrum","Duration","Frequency in other groups"],showPairs);
  $("bat-filter").onchange=()=>showPairs(batMode);

  function four(k) {
    const d=elephants[k],panel=$("four-way");
    panel.replaceChildren();
    const pick=d.times[0][0]>d.times[0][1]?2:3;
    for(const [i,times] of d.times.entries()) {
      const parts=el("div",undefined,"caller-pair");
      for (let u=0;u<2;u++) {
        const who=el("div");
        who.append(el("div",d.contexts[i][u],"eyebrow"),el("h3","Caller "+d.roles[u]));
        for(let h=0;h<2;h++) {
          const secs=times[2*u+h],track=el("span",undefined,"track"),bar=el("b");
          const line=el("div",undefined,h+2===pick?"rumble hit":"rumble");
          bar.style.width=secs*10+"%";track.append(bar);
          line.append(el("span","To "+d.roles[h+2]),track,el("span",secs.toFixed(2)+" s"));
          who.append(line);
        }
        parts.append(who);
      }
      panel.append(parts);
    }
    const correct=d.cepstral===1;
    panel.append(el("p","Both gave the longer rumble to "+d.roles[pick]+". The main test using sound quality "+
      (correct?"matched the two listeners.":"swapped the listeners.")));
    $("elephant-comments").textContent="Bars run from zero to ten seconds. "+
      (d.times.length===2?"Two calls from the first speaker to the same recipient give two eligible comparisons. The other three calls recur.":"Each bar is one recorded call.");
  }
  menu($("quartets"),elephants.map((_,i)=>"Set "+(i+1)),four);

  function navigate() {
    const name=location.hash.slice(1), link=$(name);
    const volume=link?.closest(".volume")||$("rooks");
    for (const node of document.querySelectorAll(".volume")) node.hidden=node!==volume;
    for (const a of $("volumes").querySelectorAll("a")) {
      if (a.hash==="#"+volume.id) a.setAttribute("aria-current","page");
      else a.removeAttribute("aria-current");
    }
    for (const a of document.querySelectorAll("audio")) if (a.closest(".volume")!==volume) a.pause();
    document.title=volume.querySelector("h1").textContent+" · CrowGPT";
    if (link?.tagName==="SECTION") link.scrollIntoView();
    else window.scrollTo(0,0);
    graph();
  }
  for (const [key,refs] of Object.entries(credits)) {
    for (const [title,url] of refs) {
      const a=el("a",title);
      a.href=url;a.target="_blank";a.rel="noopener noreferrer";
      $("sources-"+key).append(a);
    }
  }
  window.addEventListener("hashchange",navigate);
  navigate();
})();
