"use strict";
(() => {
  const $=id=>document.getElementById("fn-"+id);
  const data=JSON.parse(document.getElementById("evidence").textContent).finches;
  const color={ink:"var(--ink)",mate:"var(--mate)",miss:"var(--miss)",line:"var(--line)",muted:"var(--muted)",off:"var(--bar)",wash:"var(--wash)"};
  const sum=a=>a.reduce((n,v)=>n+v,0);
  const mean=a=>sum(a)/a.length;
  const pct=x=>(x*100).toFixed(2)+"%";
  const gap=x=>(x<0?"−":x>0?"+":"")+(Math.abs(x)*100).toFixed(2);
  const number=x=>x.toLocaleString("en-US");
  const side=i=>"AB"[i];
  const name=i=>"Replay "+String(i+1).padStart(2,"0");
  const sources=[...new Set(data.map(r=>r.source))].sort((a,b)=>a-b);
  const sourceIndex=r=>sources.indexOf(r.source)+1;
  function node(tag,txt) {
    const n=document.createElement(tag);
    n.textContent=txt;
    return n;
  }
  function table(id,rows,strong=-1) {
    const body=$(id).tBodies[0];
    body.replaceChildren();
    rows.forEach((cells,i)=>{
      const tr=document.createElement("tr");
      if(i===strong || (Array.isArray(strong) && strong.includes(i))) tr.className="strong";
      cells.forEach(v=>tr.append(node("td",v)));
      body.append(tr);
    });
  }
  function plot(id,height) {
    const f=$(id),w=Math.max(f.getBoundingClientRect().width,250);
    f.setAttribute("viewBox","0 0 "+w+" "+height);
    f.style.height=height+"px";
    f.replaceChildren();
    function add(tag,attrs,txt) {
      const e=document.createElementNS("http://www.w3.org/2000/svg",tag);
      for(const [k,v] of Object.entries(attrs)) e.setAttribute(k,v);
      if(txt!==undefined) e.textContent=txt;
      f.append(e);
      return e;
    }
    const label=(x,y,t,anchor="middle",fill="currentColor",bold=false)=>
      add("text",{x,y,"text-anchor":anchor,fill,"font-weight":bold?"700":"400"},t);
    const line=(x1,y1,x2,y2,stroke=color.line,width=1)=>
      add("line",{x1,y1,x2,y2,stroke,"stroke-width":width});
    return {f,w,add,label,line};
  }
  const mark=(id,n)=>[...$(id).children].forEach((b,i)=>b.setAttribute("aria-pressed",String(i===n)));
  let index=0,rule=0,low=100,high=800,drop=0;
  function response(s,lo=100,hi=800) {
    const [n,a,b]=s.times[hi];
    const hits=sum(a.slice(lo/50)),expected=sum(b.slice(lo/50));
    return {n,hits,actual:hits/n,base:expected/n,more:(hits-expected)/n,a,b};
  }
  const choice=values=>values[0]===values[1]?-1:Number(values[1]>values[0]);
  const rules=[
    ["Above baseline",s=>response(s).more,"Pick the side that replies more often than expected after a quiet start. Each side is compared with its own baseline."],
    ["Raw reply rate",s=>response(s).actual,"Pick the side that replies to a larger share of quiet starts. A bird that calls often can look responsive even at unrelated times."],
    ["All quick replies",s=>s.quick,"Count all starts followed by a first call on the other side 100–800 ms later. Skip the quiet requirement and pick the side that follows more often."],
    ["Most calls",s=>s.calls,"Pick the side with more calls in the whole session. A recording can be the busier participant."],
    ["Reverse time",s=>s.reverse,"Read each continuous segment backwards. Repeat the above-baseline rule using these reversed call times."]
  ];
  const identify=(r,i)=>choice(r.sides.map(rules[i][1]));
  const expected=[15,12,14,7,1];
  function scorecard() {
    mark("rules",rule);
    const tally=data.map(r=>identify(r,rule)===r.living);
    if(tally.filter(Boolean).length!==expected[rule]) throw Error("Unexpected finch tally");
    $("rule").textContent=rules[rule][2];
    $("hits").textContent=expected[rule]+" / 15";
    [...$("grid").children].forEach((b,i)=>{
      const pass=tally[i];
      b.textContent=(pass?"✓ ":"× ")+String(i+1).padStart(2,"0");
      b.setAttribute("aria-label",name(i)+(pass?", correct":", incorrect"));
      b.className=pass?"hit":"miss";
    });
    mark("grid",index);
    const r=data[index],winner=identify(r,rule),v=r.sides.map(s=>response(s));
    $("code").textContent=name(index)+"   /   Bird "+r.person+"   /   Source "+sourceIndex(r);
    $("winner").textContent="Rule picks side "+side(winner);
    $("key").textContent="The live bird is "+side(r.living)+".  "+(tally[index]?"Correct.":"The recording won.");
    const rows=[
      ["Starts to answer",...v.map(x=>number(x.n))],
      ["Replies",...v.map(x=>number(x.hits))],
      ["Reply rate",...v.map(x=>pct(x.actual))],
      ["Baseline",...v.map(x=>pct(x.base))],
      ["Above baseline",...v.map(x=>gap(x.more))],
      ["All quick replies",...r.sides.map(s=>number(s.quick))],
      ["All calls",...r.sides.map(s=>number(s.calls))]
    ];
    if(rule===4) rows.push(["Reversed excess",...r.sides.map(s=>gap(s.reverse))]);
    table("scores",rows,[4,2,5,6,7][rule]);
    $("note").textContent=rule===4?"Only the last row uses reversed time. Signed differences are percentage points.":"Rates use starts on the opposite side after quiet. Signed differences are percentage points. The window here is always 100–800 ms.";
  }
  function timing() {
    const {f,w,add,label,line}=plot("chart",313),r=data[index];
    const current=r.sides.map(s=>response(s,low,high));
    const top=Math.max(...current.flatMap(d=>[...d.a,...d.b].map(x=>100*x/d.n)));
    const ceiling=Math.max(1,Math.ceil(top*1.06));
    const left=36,right=w-15,unit=(right-left)/(high/50);
    const options=[];
    for(const [i,d] of current.entries()) {
      const shift=140*i,base=shift+121,ys=v=>base-86*v/(ceiling*d.n/100);
      const title="Side "+side(i)+(i===r.living?"  ·  Live listener":"  ·  Recording");
      label(0,shift+18,title,"start",color.ink,true);
      label(right+8,shift+18, gap(d.more)+(w<360?" pts":" points"),"end",color.mate,true);
      for(const y of [base-86,base]) line(left,y,right,y);
      label(left-6,base-82,ceiling+"%","end");
      label(left-6,base+4,"0","end");
      const steps=[];
      d.a.forEach((v,j)=>{
        const x=left+j*unit,y=ys(v),guide=ys(d.b[j]);
        add("rect",{x:x+1,y,width:Math.max(1,unit-2),height:base-y,
          fill:j*50>=low?color.mate:color.off,opacity:j*50>=low?0.83:0.38});
        steps.push((j?"L":"M")+x+" "+guide+" H"+(x+unit));
      });
      add("path",{d:steps.join(" "),stroke:color.miss,fill:"none","stroke-width":2.1,"stroke-dasharray":"5 2"});
      const x=left+unit*low/50;
      line(x,base-90,x,base,color.ink,1.2);
      if(i) {
        for(const tick of [0,low,high]) {
          const at=left+unit*tick/50;
          if(tick===low && (at-left<29 || right-at<36)) continue;
          label(at,base+21,tick);
        }
        label((right+left)/2,base+42,"Time after the other side started (ms)");
      }
    }
    current[0].a.forEach((_,i)=>{
      options.push([(50*i)+"–"+(50*i+50),...current.flatMap(d=>[pct(d.a[i]/d.n),pct(d.b[i]/d.n)])]);
    });
    table("bins",options,options.map((v,i)=>i).filter(i=>50*i>=low));
    f.setAttribute("aria-label",name(index)+". First starts per 50 ms. See the table below for observed and baseline rates.");
    const decide=r=>choice(r.sides.map(s=>response(s,low,high).more));
    const tally=data.filter(r=>decide(r)===r.living).length;
    const winner=decide(r);
    $("found").textContent=tally+" / 15";
    $("window-result").textContent=name(index)+" · "+(winner===-1?"Tie":("Side "+side(winner)+" "+(winner===r.living?"is correct":"is the recording")));
    table("window-stats",[
      ["Starts",...current.map(d=>number(d.n))],
      ["Replies",...current.map(d=>number(d.hits))],
      ["Rate",...current.map(d=>pct(d.actual))],
      ["Baseline",...current.map(d=>pct(d.base))],
      ["Extra points",...current.map(d=>gap(d.more))]
    ],4);
    $("window-note").textContent=(low===100&&high===800)?"This is the original test. Replay 03 has the smallest lead at only 0.40 points.":"This is a sensitivity check. The original prediction uses 100–800 ms. Repeated birds limit how far either score can generalize.";
    mark("presets",low===100&&high===800?0:low===200&&high===1000?1:-1);
  }
  function paired() {
    mark("exclude",drop);
    const r=data[index];
    const points=sources.map(source=>{
      const rows=data.filter(v=>v.source===source);
      return [0,drop+1].map(j=>mean(rows.map(v=>100*v.weak[j])));
    });
    const selected=sourceIndex(r)-1;
    const {w,f,add,label,line}=plot("sources",290);
    const min=-5,max=25;
    const x=v=>40+(w-58)*(v-min)/(max-min);
    const height=i=>21+i*29;
    add("rect",{x:0,y:height(selected)-13,width:w,height:26,fill:color.wash,rx:4});
    for(let v=min;v<=max;v+=5) {
      line(x(v),8,x(v),height(7)+12,v===0?color.ink:color.line);
      label(x(v),257,v===0?"0":(v>0?"+":"−")+Math.abs(v));
    }
    label(w/2,282,"Weaker direction (percentage points)");
    const alt=[];
    for(const [i,[live,replay]] of points.entries()) {
      const h=height(i);
      label(5,h+4,String(i+1),"start",color.ink,i===selected);
      line(x(replay),h,x(live),h,color.muted,1.5);
      add("rect",{x:x(replay)-4.5,y:h-4.5,width:9,height:9,fill:color.miss});
      add("circle",{cx:x(live),cy:h,r:5.5,fill:color.mate});
      alt.push("Source "+(i+1)+", live "+live.toFixed(2)+", replay "+replay.toFixed(2)+".");
    }
    f.setAttribute("aria-label","Weaker response in percentage points. "+alt.join(" "));
    const diff=mean(points.map(([a,b])=>a-b));
    if(diff.toFixed(2)!==["9.83","10.08"][drop]) throw Error("Unexpected source mean");
    $("advantage").textContent="+"+diff.toFixed(2);
    $("why").textContent="The weaker direction was stronger with both birds live for all eight sources.";
    const group=data.filter(v=>v.source===r.source);
    table("one",[["Source "+(selected+1),...points[selected].map(x=>gap(x/100))],
                  [name(index),gap(r.weak[0]),gap(r.weak[drop+1])]],1);
    $("echo").textContent=number(r.matched)+" starts matched in this replay. "+
      (drop?"For this check we removed 5,964 possible echoes across the 15 replays.":"The source average uses "+(group.length===1?"only this replay.":group.length+" replays."));
  }
  function change(i) {
    index=i;
    $("session").value=String(i);
    scorecard();timing();paired();
  }
  function times(from,to) {
    low=from;high=to;
    $("from").value=String(low);
    $("to").value=String(high);
    for (const option of $("from").options) option.disabled=Number(option.value)>=high;
    for (const option of $("to").options) option.disabled=Number(option.value)<=low;
    timing();
  }
  rules.forEach(([text],i)=>{
    const b=node("button",text);
    b.onclick=()=>{rule=i;scorecard();};
    $("rules").append(b);
  });
  data.forEach((r,i)=>{
    const b=node("button","");
    b.setAttribute("aria-controls","fn-card");
    b.onclick=()=>change(i);
    $("grid").append(b);
    $("session").add(new Option(name(i)+" · Bird "+r.person,i));
  });
  $("session").onchange=e=>change(Number(e.target.value));
  for (let i=50;i<1000;i+=50) $("from").add(new Option(number(i)+" ms",i));
  for (let i=400;i<=1000;i+=100) $("to").add(new Option(number(i)+" ms",i));
  $("from").onchange=e=>times(Number(e.target.value),high);
  $("to").onchange=e=>times(low,Number(e.target.value));
  [...$("presets").children].forEach((b,i)=>{b.onclick=()=>i?times(200,1000):times(100,800);});
  [...$("exclude").children].forEach((b,i)=>{b.onclick=()=>{drop=i;paired();};});
  times(100,800);
  change(0);
  const draw=()=>{
    if(!document.getElementById("finches").hidden){timing();paired();}
  };
  window.addEventListener("hashchange",draw);
  window.addEventListener("resize",draw);
})();
