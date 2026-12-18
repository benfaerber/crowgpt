"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const data = JSON.parse($("study").textContent);
  const state = {rule:"individual", omit:"", group:0, bird:6, expanded:false};
  const labels = ["Colony A", "Colony B"];
  const help = {
    individual:"Count two individually identified calls when their starts are no more than one second apart.",
    groups:"Count only overlaps lasting at most one second in which the observer listed exactly two clear names. Each bird counts once.",
    combined:"Add the individually timed links and the two-name overlaps. Count each group member once in the individual totals.",
    later:"Move the window out to more than two through twelve seconds. This is a wider window, so scores have a different scale."
  };
  const units = {individual:"close starts", groups:"overlaps", combined:"links", later:"later starts"};
  const create = (tag, name, content) => {
    const el = document.createElement(tag);
    if (name) el.className = name;
    if (content !== undefined) el.textContent = content;
    return el;
  };
  const dateLabel = d => new Intl.DateTimeFormat("en-GB", {day:"numeric",month:"short",year:"numeric",timeZone:"UTC"})
    .format(new Date(Date.UTC(+d.slice(0,4), +d.slice(4,6)-1, +d.slice(-2))));
  for (const [h, g] of data.groups.entries()) {
    const select = create("optgroup");
    select.label = labels[h];
    for (const day of g.days) select.append(new Option(dateLabel(day.date),day.date));
    $("omit").append(select);
  }
  const fmt = v => v.toLocaleString("en-US");
  const pct = v => (100*v).toFixed(1)+"%";
  function rank(g) {
    const size = g.birds.length;
    const totals = Array(size).fill(0);
    const m = Array.from({length:size},()=>Array(size).fill(0));
    const useGroups = ["combined","groups"].includes(state.rule);
    const useCalls = state.rule!=="groups";
    const later = state.rule==="later";
    let days = 0;
    for (const t of g.days) {
      if (t.date===state.omit) continue;
      let k=0;
      days++;
      for (let i=0;i<size;i++) {
        totals[i]+=(useGroups?t.p[i]:0)+(useCalls?t.n[i]:0);
        for (let j=i+1;j<size;j++,k++) {
          m[i][j]+=(useGroups?t.groups[k]:0)+(useCalls?(later?t.later[k]:t.starts[k]):0);
          m[j][i]=m[i][j];
        }
      }
    }
    const ranked=g.birds.map((bird,i) => {
      const rows=g.birds.map((name,j)=>({j,name,mate:g.partners[i].includes(j),
        n:m[i][j], score:m[i][j]/Math.sqrt(Math.max(1,totals[i]*totals[j]))}))
        .filter(r=>r.j!==i).sort((a,b)=>b.score-a.score||a.j-b.j);
      const first=rows[0].score>rows[1].score ? rows[0].j : -1;
      const paired=g.partners[i].length>0;
      const hit=g.partners[i].includes(first);
      return {bird,i,rows,first,paired,hit};
    });
    return {ranked,totals,days,wins:ranked.filter(z=>z.hit).length,eligible:ranked.filter(z=>z.paired).length};
  }
  function choose(h,i) {
    state.group=h;
    state.bird=i;
    state.expanded=false;
    draw();
  }
  function colony(g,h,chart) {
    const block=create("div","aviary");
    const header=create("div","group-title");
    header.append(create("b",null,labels[h]+" · "+chart.days+" dates"),
      create("span",null,chart.wins+" of "+chart.eligible+" mate first"));
    block.append(header);
    const list=create("div","bird-list");
    for (const entry of chart.ranked) {
      const {i,bird,paired,hit}=entry;
      const status = hit?"Mate first":paired?"Mate missed":"Unpaired";
      const key="bird-"+h+"-"+i;
      const button=create("button");
      button.id=key;
      button.setAttribute("aria-label",bird+" · "+status);
      button.setAttribute("aria-pressed",String(state.group===h && state.bird===i));
      button.append(create("span",hit?"hit":paired?"miss":"small",hit?"✓":paired?"×":"–"),document.createTextNode(bird));
      button.onclick=()=>{
        choose(h,i);
        $(key).focus({preventScroll:true});
        if (matchMedia("(max-width: 740px)").matches) $("focal").closest(".ranking").scrollIntoView({block:"nearest"});
      };
      list.append(button);
    }
    block.append(list);
    return block;
  }
  function showRanking(g,r) {
    const i=state.bird, entry=r.ranked[i], names=g.birds;
    const {rows,first,paired,hit,bird}=entry;
    const mateNames=g.partners[i].map(j=>names[j]);
    const top=rows[0];
    $("colony").textContent=labels[state.group]+"  /  "+fmt(r.totals[i])+" "+(state.rule==="individual"||state.rule==="later"?"calls":"participations");
    $("focal").textContent=bird;
    const note=first<0?"There is no sole winner.":names[first]+" ranks first.";
    const partners=paired ? "The study lists "+mateNames.join(" and ")+" as "+bird+"’s "+(mateNames.length===1?"mate.":"mates."):"No mate was listed. This bird is outside the group of 16.";
    $("verdict").textContent=hit&&mateNames.length===1?
      bird+"’s recorded mate, "+names[first]+", ranks first.":note+" "+partners;
    $("chart").replaceChildren();
    for (const row of rows.slice(0,state.expanded?rows.length:7)) {
      const item=create("div","chart-line"+(row.mate?" mate":""));
      item.setAttribute("role","listitem");
      const title=create("span","candidate",row.name);
      if (row.mate) title.append(create("small",null,"Mate"));
      const column=create("span","metric");
      const span=create("span","track");
      const mark=create("b");
      mark.style.width=(top.score?100*row.score/top.score:0)+"%";
      span.append(mark);
      column.append(span,create("span",null,row.score.toFixed(3)));
      item.append(title,column,create("span",null,fmt(row.n)));
      $("chart").append(item);
    }
    $("rest").hidden=rows.length<=7;
    $("rest").setAttribute("aria-expanded",String(state.expanded));
    $("rest").textContent=state.expanded?"Show fewer matches":"Show all "+rows.length+" matches";
    $("formula").textContent=first<0?"A tie is never a first-place hit.":
      names[first]+" and "+bird+" had "+fmt(top.n)+" "+units[state.rule]+". Their score is "+
      fmt(top.n)+" ÷ √("+fmt(r.totals[i])+" × "+fmt(r.totals[first])+") = "+top.score.toFixed(3)+".";
    let reverse="";
    if (first>=0) {
      const back=r.ranked[first].first;
      reverse=back===i?"They are each other’s top match.":back<0?names[first]+" has no sole top match.":
        names[first]+"’s own top match is "+names[back]+".";
    }
    if (!hit && paired) {
      const order=rows.findIndex(z=>z.mate);
      if (first>=0) reverse+=" "+rows[order].name+" ranks "+(1+order)+" for "+bird+".";
    }
    $("reverse").textContent=reverse;
  }
  function draw() {
    const charts=data.groups.map(rank);
    for (const b of $("methods").children) b.setAttribute("aria-pressed",String(state.rule===b.dataset.rule));
    $("meaning").textContent=help[state.rule];
    $("birds").replaceChildren(...charts.map((c,h)=>colony(data.groups[h],h,c)));
    const total=charts.reduce((a,z)=>a+z.wins,0);
    $("wins").textContent=total+" / 16";
    const quoted=data.summary[state.rule];
    $("interval").textContent=state.omit?"Omitting "+dateLabel(state.omit)+" only.":quoted?
      "Middle 95% after resampling dates · "+quoted.top_dates.join(" to ")+" hits":
      "A wider comparison to check slower co-activity.";
    charts.forEach((c,h)=>{
      const g=data.groups[h], check=g.check[state.rule];
      const omit=g.days.find(d=>d.date===state.omit);
      const expected=omit?omit.without[state.rule]:check.top;
      if ((!omit && check.first!==c.wins)||c.ranked.some((e,i)=>e.first!==expected[i])) {
        throw new Error("Ranking check failed");
      }
    });
    showRanking(data.groups[state.group],charts[state.group]);
  }
  for (const btn of $("methods").children) btn.onclick=()=>{
    state.rule=btn.dataset.rule;
    draw();
  };
  $("omit").onchange=()=>{ state.omit=$("omit").value; draw(); };
  $("rest").onclick=()=>{ state.expanded=!state.expanded;draw(); };
  draw();

  const clips=[
    ["A pair","Two mates alternate","Gigi and Bashir are one another’s strongest timing match. Each also has enough voice examples on other days for the listener to name all four calls here.","Gigi"],
    ["Other birds","The same pattern, different ties","Connelly and Leo also alternate across four calls. Connelly was not a recorded mate of Leo. For Leo, using only separate starts puts Connelly above Cassandra.","Leo"],
    ["False switch","One bird, three calls","The machine switches to Brain in the middle of three calls from Kafka. The false change even looks like a real partnership because the two belonged to a triad.","Kafka"],
    ["Two at once","Hearing both mates","One mark covers both birds. A model trained on single calls picked Bashir and Jonas. After training on randomly mixed calls it named both participants here.","Bashir"],
    ["Missed pair","Both names wrong","The observer listed Bussell and Fry. The mixed model chose two other birds. This same-sex partnership often eluded the listener even when the time was given.","Bussell"]
  ];
  const audio=$("player");
  let current, animation;
  function tick() {
    if (!current) return;
    const pos=audio.currentTime||0;
    const t=Math.min(1,pos/current.length);
    $("seek").value=String(Math.round(t*1000));
    $("seek").setAttribute("aria-valuetext",pos.toFixed(2)+" seconds");
    $("line").style.left=100*t+"%";
    $("clock").textContent=pos.toFixed(2)+" / "+current.length.toFixed(2)+" s";
  }
  function animate() {
    tick();
    if (!audio.paused&&!audio.ended) animation=requestAnimationFrame(animate);
  }
  function display(row,guessed) {
    const field=$(guessed?"guess":"truth");
    const simultaneous=row.model==="overlap";
    field.replaceChildren();
    (guessed?row.pred:row.ref).forEach((name,j)=>{
      const wrong=guessed&&(simultaneous?!row.ref.includes(name):name!==row.ref[j]);
      if (j) field.append(document.createTextNode(simultaneous?" + ":" → "));
      const span=create("span",wrong?"miss":null,name);
      field.append(span);
    });
  }
  function pickClip(k) {
    audio.pause();
    const [_,title,note,bird]=clips[k];
    current=data.examples[k];
    const h=current.year===2020?0:1;
    [...$("examples").children].forEach((btn,i)=>btn.setAttribute("aria-pressed",String(i===k)));
    $("clip-type").textContent=labels[h]+"  /  "+(current.model==="stream"?"Continuous sound":"Given an overlap");
    $("clip-name").textContent=title;
    $("clip-note").textContent=note;
    display(current,false);
    display(current,true);
    $("visit").textContent="See "+bird+"’s timing matches ↑";
    $("visit").onclick=()=>{
      state.rule="individual";
      state.omit="";
      $("omit").value="";
      choose(h,data.groups[h].birds.indexOf(bird));
      $("rank").scrollIntoView();
      document.querySelector("#birds [aria-pressed=true]").focus({preventScroll:true});
    };
    $("plot").src=current.image;
    $("plot").alt="Spectrogram of "+current.ref.join(", ")+" with "+current.segments.length+" observer marks over "+current.length.toFixed(2)+" seconds";
    $("bands").replaceChildren(...current.segments.map(([a,b])=>{
      const bar=create("i");
      bar.style.left=(100*a/current.length)+"%";
      bar.style.width=(100*(b-a)/current.length)+"%";
      return bar;
    }));
    audio.src=current.audio;
    audio.defaultPlaybackRate=Number($("speed").value);
    audio.playbackRate=audio.defaultPlaybackRate;
    audio.load();
    tick();
  }
  audio.onplay=()=>{ $("play").textContent="Ⅱ Pause";cancelAnimationFrame(animation);animate(); };
  audio.onpause=()=>{ $("play").textContent="▶ Play";cancelAnimationFrame(animation);tick(); };
  audio.onended=tick;
  audio.onloadedmetadata=tick;
  $("speed").onchange=()=>{audio.defaultPlaybackRate=Number($("speed").value);audio.playbackRate=audio.defaultPlaybackRate;};
  $("play").onclick=async()=>{
    if (!audio.paused) audio.pause();
    else {
      if (audio.ended) audio.currentTime=0;
      try {await audio.play();} catch (e) {if (e.name!=="AbortError") $("clock").textContent="Audio unavailable";}
    }
  };
  $("seek").oninput=()=>{audio.currentTime=Number($("seek").value)/1000*current.length;tick();};
  for (const [k,[label]] of clips.entries()) {
    const b=create("button",null,label);
    b.onclick=()=>pickClip(k);
    $("examples").append(b);
  }
  pickClip(0);

  function metric(num,text) {
    const node=create("div","result");
    node.append(create("b",null,num),create("p",null,text));
    return node;
  }
  for (const [key,results] of Object.entries(data.listener)) {
    const v=results.stream;
    const p=results.marked;
    const section=create("article");
    const fresh=key==="fresh";
    section.append(create("div","eyebrow",fresh?"Additional dates":"Development recordings"),
      create("h3",null,(fresh?results.hours.toFixed(2):"23.25")+" hours · "+(fresh?10:18)+" dates"),
      create("p",null,fresh?"The listener had never heard these dates. The birds were familiar and their written labels had been studied.":"Each date was held out for prediction. These recordings also informed later choices about the method."),
      metric(v.accepted?pct(v.precision):'—',v.accepted?fmt(v.both_right)+" of "+fmt(v.accepted)+" flagged changes matched both names in the reference.":"No changes were flagged."),
      metric(pct(v.recall),fmt(v.both_right)+" of "+fmt(v.ref)+" known changes were recovered with both names right."),
      metric(pct(p.exact/p.total),p.exact+" of "+p.total+" marked overlaps had both names right after training on mixed calls. Solo training got "+p.control+"."));
    const unknown=Object.entries(v.off_target_types).filter(([kind])=>kind.includes("unreviewed"))
      .reduce((n,[kind,count])=>n+count,0);
    if (unknown) {
      section.append(create("p",null,fmt(unknown)+" of the "+fmt(v.accepted)+" flags involved unreviewed time. The model’s true accuracy there is unknown. Among the remaining "+fmt(v.accepted-unknown)+", "+fmt(v.both_right)+" matched both names."));
    }
    if (fresh && results.quarter) {
      const q=results.quarter;
      section.append(create("p",null,"The top quarter by confidence got both names in "+q.right+" of "+q.count+" overlaps across "+q.days+" dates. Just "+q.pairs+" different pairs contributed. The date-weighted gain over solo training on all clips missed the planned target."));
    }
    $("tests").append(section);
  }
  for (const [title,url] of data.credits) {
    const link=create("a",null,title);
    link.href=url;link.target="_blank";link.rel="noopener noreferrer";
    $("credits").append(link);
  }
})();
