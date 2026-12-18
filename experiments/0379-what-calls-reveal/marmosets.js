"use strict";
(() => {
  const {$,el,tabulate,buttons,pct,delta,fmt,mean,assert,color,frame}=noteTools();
  const {groups,shifts,cases}=JSON.parse($("evidence").textContent).primate;
  const statements=[
    "At five seconds, 18 of 21 animals started again less often. By ten seconds the average gap was under one point.",
    "The early dip appears here too. The same four parents took part across the five cohorts.",
    "Just five of ten siblings showed the dip at five seconds. Giving each exchange equal weight changes its sign.",
    "These animals were recorded alone on different dates. At five seconds there was little difference. The same recordings appear in many artificial pairs."
  ];
  let sample=0,tick=10;
  function curve() {
    const {curves,animals,cases:n}=groups[sample];
    const f=frame("pa-curve",.8,[0,10],w=>(w>450?[0,1,2,3,4,5,6,7,8,9,10]:[0,2,4,6,8,10]).map(x=>[x,x===10?"10 s":x]),268);
    f.rule(f.x(tick/2),f.y(.8),f.x(tick/2),f.y(0),color.ink,1.25);
    for (const [i,v] of curves.entries()) f.curve([[0,0],...v.map((u,k)=>[(k+1)/2,u])],i);
    curves.forEach((v,i)=>f.point(tick/2,v[tick-1],i));
    const [a,b]=curves.map(v=>v[tick-1]);
    $("pa-where").textContent=(tick/2)+" s";
    $("pa-curve").setAttribute("aria-label","A restarted in "+pct(a,2)+" after B started and "+pct(b,2)+" at comparable moments by "+(tick/2)+" seconds.");
    $("pa-diff").textContent=delta(a-b);
    $("pa-case").textContent="Chance of a new start by A, measured every half second. Each series shows "+fmt(n)+" exchanges. The lines join measurements.";
    $("pa-insight").textContent=statements[sample];
    $("pa-foot").textContent="Averaged across "+animals+(sample===1?" adult roles in twin cohorts.":" animals.");
    tabulate("pa-values",[["B started",pct(a,2)],["Matched point",pct(b,2)]]);
    tabulate("pa-all",curves[0].map((u,i)=>[(i+1)/2,pct(u,2),pct(curves[1][i],2),delta(u-curves[1][i])]));
    $("pa-all").tBodies[0].rows[tick-1].className="strong";
  }
  function clock(t) {
    tick=t;$("pa-time").value=t;curve();
  }
  $("pa-time").oninput=e=>clock(+e.target.value);
  $("pa-five").onclick=()=>clock(10);
  $("pa-ten").onclick=()=>clock(20);
  buttons("pa-groups",i=>{sample=i;curve();});
  buttons("sh-clock",i=>{
    const r=shifts[i],gaps=[];
    $("sh-chances").replaceChildren();
    for(const [j,a] of [r.real,r.shift].entries()) {
      const gap=a[1]-a[0];gaps.push(gap);
      const node=el("div","", "sh-row");
      node.append(el("strong",j?"Shifted clock":"Real clock"),el("span",delta(gap)+" pp","small"));
      a.forEach((v,h)=>{
        const bar=el("div",undefined,"track");
        const b=el("b");b.style.width=v*200+"%";bar.append(b);
        node.append(bar,el("span",pct(v,2)));
      });
      $("sh-chances").append(node);
    }
    $("sh-diff").textContent=delta(gaps[0]-gaps[1]);
    $("sh-read").textContent=[
      "Both clocks show a large early deficit. The actual interruptions drew slightly more returns than the shifted ones.",
      "Both clocks now favor interruptions. The advantage is smaller in the real exchanges.",
      "The ten-second gap is larger than on the shifted clock. It shrinks when we compare similar parent calls below."
    ][i];
    const [p,q]=r.real_y;
    $("sh-counts").textContent="Bars run from 0 to 50%. Raw counts on the real clock were "+fmt(p)+" / 32,952 after other starts and "+fmt(q)+" / 884 after interruptions. Percentages give each youngster equal weight.";
  });

  const rows=[0,1,2,3].map(rule=>cases.map((c,k)=>{
    const matches=c.choices.filter(v=>rule<2||Math.abs(v[0])>=20000);
    return {...c,k,matches:rule%2?matches.slice(0,1):matches};
  }).filter(c=>c.matches.length));
  let rule=0,caseIndex=9,control=0;
  const seconds=v=>(v/1000).toFixed(2)+" s";
  const offset=t=>seconds(Math.abs(t))+(t<0?" before":" after");
  function intervals() {
    const c=rows[rule][caseIndex],other=c.matches[control];
    const svg=$("mi-intervals");
    const w=Math.max(svg.getBoundingClientRect().width,246);
    svg.setAttribute("viewBox","0 0 "+w+" 255");
    svg.replaceChildren();
    const left=Math.min(-c.real[1],-other[1],c.on)-300,right=c.off+10000;
    const x=t=>6+(w-14)*(t-left)/(right-left);
    function draw(kind,props,txt){
      const e=document.createElementNS("http://www.w3.org/2000/svg",kind);
      for(const [key,value] of Object.entries(props)) e.setAttribute(key,value);
      if(txt!==undefined)e.textContent=txt;
      svg.append(e);
    }
    const label=(u,y,s,anchor="start",fill="currentColor",bold=400)=>draw("text",{x:u,y,fill,"font-weight":bold,"text-anchor":anchor},s);
    const line=(u,v,y0,y1,stroke="var(--line)",width=1,dash="none")=>draw("line",{x1:u,x2:v,y1:y0,y2:y1,stroke,"stroke-width":width,"stroke-dasharray":dash});
    const times=other.slice(2),origin=-other[0]-other[1]-c.off,seen=times.includes(origin);
    for(const [i,d] of [c.real,other].entries()){
      const base=i*104+20;
      const starts=d.slice(2);
      label(6,base,i?"Comparison":"Interrupted",undefined,color.ink,"700");
      label(w-8,base,starts.length?"Return at +"+seconds(starts[0]):"No return","end",starts.length?color.a:color.ink);
      draw("rect",{x:x(c.off),y:base+13,width:x(right)-x(c.off),height:61,fill:"var(--wash)"});
      line(x(c.off),x(c.off),base+13,base+74,color.ink,1,"3 2");
      line(x(0),x(0),base+20,base+70,"var(--bar)");
      draw("rect",{x:x(-d[1]),y:base+24,width:x(0)-x(-d[1]),height:14,fill:color.a});
      draw("rect",{x:x(c.on),y:base+47,width:x(c.off)-x(c.on),height:14,fill:i?"none":color.b,
          ...(i?{stroke:color.b,"stroke-dasharray":"4 2","stroke-width":1.5}:{})});
      for (const t of starts){
        const special=i&&t===origin;
        line(x(c.off+t),x(c.off+t),base+22,base+43,special?color.b:color.a,3);
        draw("circle",{cx:x(c.off+t),cy:base+22,r:3.5,fill:special?color.b:color.a});
      }
    }
    line(x(c.off),x(right),219,219,color.ink);
    for(const ms of [0,5000,10000]){
      const u=x(c.off+ms);
      line(u,u,215,224,color.ink);
      label(u,238,ms===0?"End":(ms/1000)+" s",ms===10000?"end":ms===0?"start":"middle");
    }
    const taken=seen?" The orange mark in the comparison is the interrupted call itself.":"";
    const story="Both parent calls have "+(c.pulses===2?"two pulses":"one pulse")+". The youngster began "+offset(c.on)+" the parent finished. Marks show parent returns in the shaded ten seconds."+taken;
    $("mi-which").textContent=story;
    $("mi-intervals").setAttribute("aria-label",story);
  }
  function selectCase(idx) {
    caseIndex=idx;control=0;
    const r=rows[rule][idx];
    $("mi-case").selectedIndex=idx;
    $("mi-control").replaceChildren(...r.matches.map(([dt],i)=>new Option(offset(dt),i)));
    intervals();
  }
  function chooseRule(i) {
    const current=rows[rule][caseIndex].k;
    rule=i;
    const shown=rows[i],by=Array.from({length:10},()=>[]);
    for (const item of shown) by[item.kid].push([Number(item.real.length>2),mean(item.matches.map(v=>Number(v.length>2)))]);
    const [a,b]=[0,1].map(k=>mean(by.map(s=>mean(s.map(z=>z[k])))));
    assert(Math.round((a-b)*10000)===[-47,-653,82,163][i],"Control comparison changed");
    $("mi-support").textContent=shown.length+" interruptions · 10 youngsters";
    $("mi-diff").textContent=delta(a-b);
    tabulate("mi-results",[["Interrupted",pct(a,2)],["Comparison",pct(b,2)]]);
    $("mi-text").textContent=[
      "Similar rates. The large raw deficit no longer appears when the parent is at the same point in a similar call.",
      "The nearest match can use the interruption itself as its answer. This creates a deficit even for fictitious interruptions.",
      "With at least 20 seconds of separation the difference remains small. Four interruptions lose every match.",
      "The nearest match with at least 20 seconds of separation reverses the sign of the unguarded difference."
    ][i];
    $("mi-case").replaceChildren(...shown.map(c=>new Option("Case "+(c.k+1)+" · "+c.matches.length+(c.matches.length===1?" match":" matches"),c.k)));
    selectCase(Math.max(0,shown.findIndex(c=>c.k===current)));
  }
  $("mi-case").onchange=e=>selectCase(e.target.selectedIndex);
  $("mi-control").onchange=e=>{control=e.target.selectedIndex;intervals();};
  buttons("mi-rules",chooseRule);
  $("mi-example").onclick=()=>{
    $("mi-rules").children[1].click();
    selectCase(9);
  };
  const watch=new ResizeObserver(items=>{
    for (const item of items) if(item.contentRect.width>0) {
      if(item.target.id==="pa-curve") curve();else intervals();
    }
  });
  watch.observe($("pa-curve"));
  watch.observe($("mi-intervals"));
})();
