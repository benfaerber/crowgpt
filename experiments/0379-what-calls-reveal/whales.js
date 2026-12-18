"use strict";
(() => {
  const $=id=>document.getElementById("wv-"+id);
  const {items,modes}=JSON.parse(document.getElementById("evidence").textContent).whales;
  const mean=x=>x.reduce((n,v)=>n+v,0)/x.length;
  const abs=Math.abs;
  const us=1e6;
  function parts(q,mode) {
    return q.starts.map(([a,b,c],i)=>{
      const [m,n]=q.length[i];
      return mode===1 ? [b-a-m,c-b-n] : mode===2 ? [m,n] : [b-a,c-b];
    });
  }
  function difference(q,m=0) {
    const [[a,b],[x,y]]=parts(q,m);
    return [(abs(a-x)+abs(b-y))/2000,(abs(a-y)+abs(b-x))/2000];
  }
  function gain(q) {
    const [one,two]=difference(q);
    return two-one;
  }
  function dayName(i) {return i===0 ? "Extra day" : "Day "+i;}
  function entry(i) {return i<456 ? i+1 : i-455;}
  function el(tag,text,cls) {
    const node=document.createElement(tag);
    if (text!==undefined) node.textContent=text;
    if(cls) node.className=cls;
    return node;
  }
  function svg(parent,tag,opt,label) {
    const node=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [k,v] of Object.entries(opt)) node.setAttribute(k,v);
    if(label!==undefined) node.textContent=label;
    parent.append(node);
    return node;
  }
  const ink="var(--ink)", mate="var(--mate)", miss="var(--miss)", soft="var(--line)";
  const line=(parent,x,y,x2,y2,color,width=1)=>svg(parent,"line",{x1:x,x2,y1:y,y2,stroke:color,"stroke-width":width});
  const label=(parent,x,y,text,align="middle",fill="currentColor",strong=false)=>
    svg(parent,"text",{x,y,fill,"text-anchor":align,class:strong?"strong":""},text);
  function selectButton(id,n) {
    [...$(id).children].forEach((b,i)=>b.setAttribute("aria-pressed",String(i===n)));
  }
  const pos=items.slice(0,456).filter(q=>q.voices===2 && gain(q)>0).sort((x,y)=>gain(x)-gain(y));
  let i=items.indexOf(pos[Math.floor(pos.length/2)]), swap=false, mode=0;
  let times, original, span, xPosition, playhead, daily, cursor=0;
  const audio=$("audio");
  for(const [index,q] of items.entries()) {
    const d=gain(q);
    const opt=el("option",dayName(q.day)+" · "+entry(index)+" · "+(d===0?"Tie":d>0?"Closer":"Further"));
    opt.value=index;
    $("case").append(opt);
  }
  function crossed(raw) {
    const [[a,b,c],[q,r,s]]=raw;
    return [[a,b,c],[2*r-s,r,2*r-q]];
  }
  function timeline() {
    const fig=$("score"),w=fig.clientWidth;
    if(!w || !times) return;
    fig.replaceChildren();
    fig.setAttribute("viewBox","0 0 "+w+" 178");
    const left=30,right=w-19;
    const X=t=>left+(right-left)*(t-original)/span;
    xPosition=X;
    const step=span/1000/(w>460?8:5);
    const tick=[500,1000,2000,3000,4000,5000,10000].find(s=>s>=step)*1000;
    for(let t=Math.ceil(original/tick)*tick;t<=original+span;t+=tick) {
      const x=X(t);
      line(fig,x,19,x,148,soft).setAttribute("stroke-dasharray","2 5");
      label(fig,x,167,(t/us).toFixed(0)+" s");
    }
    for(const [j,seq] of times.entries()) {
      const y=44+j*77, color=j?miss:mate;
      label(fig,0,y+4,j?"B":"A","start",color,true);
      line(fig,X(seq[0]),y,X(seq[2]),y,color,1.5);
      for(const [n,t] of seq.entries()) {
        const x=X(t);
        line(fig,x,y-16,x,y+16,color,3);
        if(n===1) svg(fig,"circle",{cx:x,cy:y,r:5,fill:color});
        if(n>0 && x-X(seq[n-1])>=54) {
          const v=((t-seq[n-1])/us).toFixed(2)+" s";
          label(fig,(x+X(seq[n-1]))/2,y-10,v,"middle",color,true);
        }
      }
    }
    playhead=line(fig,0,12,0,148,ink,1.5);
    playhead.setAttribute("visibility","hidden");
    fig.setAttribute("aria-label",(swap?"Modified intervals":"Measured intervals")+
      ". Middle starts marked by dots. Time in seconds relative to A’s middle start. "+
      times.map((s,n)=>(n?"B":"A")+" at "+s.map(v=>(v/us).toFixed(3)).join(", ")).join(". "));
    clock();
  }
  function clock() {
    const t=audio.currentTime*Number($("speed").value);
    $("elapsed").textContent=t.toFixed(1)+" / "+(span/us).toFixed(1)+" s";
    if (playhead) {
      const x=xPosition(original+t*us);
      playhead.setAttribute("x1",x);
      playhead.setAttribute("x2",x);
      playhead.setAttribute("visibility",!audio.paused || t>0 && !audio.ended?"visible":"hidden");
    }
  }
  function tick() {
    clock();
    if(!audio.paused) cursor=requestAnimationFrame(tick);
  }
  // Synthesize short, gently decaying notes. Keep one second on the clock
  // tied to one second of measured time, even if the speed control changes.
  function notes() {
    const sr=16000, speed=Number($("speed").value);
    const length=Math.ceil(span/us*sr/speed);
    const data=new ArrayBuffer(44+4*length), view=new DataView(data);
    const wave=new Int16Array(data,44);
    function ascii(off,s){for(let i=0;i<s.length;i++) view.setUint8(off+i,s.charCodeAt(i));}
    function put(off,v){view.setUint32(off,v,true);}
    ascii(0,"RIFF");put(4,36+4*length);ascii(8,"WAVEfmt ");put(16,16);
    view.setUint16(20,1,true);view.setUint16(22,2,true);
    put(24,sr);put(28,4*sr);view.setUint16(32,4,true);view.setUint16(34,16,true);
    ascii(36,"data");put(40,4*length);
    for (const [k,seq] of times.entries()) for(const t of seq) {
      const start=Math.round((t-original)/us*sr/speed);
      const hz=k?740:392;
      for(let a=0;a<.16*sr && start+a<length;a++) {
        const v=a/sr;
        const z=2*Math.PI*v*hz;
        const envelope=Math.min(1,v/.004)*Math.exp(-34*v)*Math.min(1,(.16-v)/.04);
        const pulse=7000*envelope*(Math.sin(z)+.25*Math.sin(2*z));
        wave[2*(start+a)+k]+=Math.round(pulse);
        wave[2*(start+a)+1-k]+=Math.round(.28*pulse);
      }
    }
    const bytes=new Uint8Array(data);
    let binary="";
    for(let p=0;p<bytes.length;p+=16384) binary+=String.fromCharCode(...bytes.subarray(p,p+16384));
    return "data:audio/wav;base64,"+btoa(binary);
  }
  function stop() {
    audio.pause();
    if(audio.hasAttribute("src")){audio.removeAttribute("src");audio.load();}
    $("play").textContent="Play timing";
    cancelAnimationFrame(cursor);
  }
  audio.onplay=()=>{$("play").textContent="Pause";cancelAnimationFrame(cursor);tick();};
  audio.onpause=()=>{$("play").textContent=audio.ended?"Replay":"Play timing";cancelAnimationFrame(cursor);clock();};
  audio.onended=()=>{$("play").textContent="Replay";clock();};
  $("play").onclick=async()=>{
    if(!audio.paused) {audio.pause();return;}
    if(!audio.hasAttribute("src")) audio.src=notes();
    try {await audio.play();}
    catch(e) {if(e.name!=="AbortError") $("elapsed").textContent="Playback unavailable";}
  };
  function inspect() {
    stop();
    const q=items[i],other=crossed(q.starts);
    const all=[...q.starts.flat(),...other.flat()];
    const margin=Math.max(.45*us,(Math.max(...all)-Math.min(...all))*.045);
    original=Math.min(...all)-margin;
    span=Math.max(...all)+margin-original;
    times=swap?other:q.starts;
    $("case").value=i;
    selectButton("order",Number(swap));
    $("n").textContent=entry(i)+" of "+(q.day?456:9);
    $("label").textContent=dayName(q.day)+" · "+q.voices+" voices in exchange";
    const delta=times.map(([a,b,c])=>[b-a,c-b]);
    const [p,r]=delta;
    const out=$("values");
    out.replaceChildren();
    for(const [name,x,y] of [["Whale A",...p],["Whale B",...r],["Difference",abs(p[0]-r[0]),abs(p[1]-r[1])]]) {
      const row=el("tr");
      row.append(el("td",name),el("td",(x/us).toFixed(3)+" s"),el("td",(y/us).toFixed(3)+" s"));
      out.append(row);
    }
    const diff=difference(q),g=gain(q),d=diff[Number(swap)];
    const fmt=x=>x>0 && x<1?"under 1":String(Math.round(x));
    $("status").textContent=fmt(d)+" ms average difference";
    $("gap").textContent=g===0?"Both orders give the same average difference.":
      "The recorded order is "+fmt(abs(g))+" ms "+(g>0?"closer":"further apart")+" than the swap.";
    timeline();
  }
  $("case").onchange=e=>{i=Number(e.target.value);swap=false;inspect();};
  $("speed").onchange=()=>{stop();clock();};
  $("left").onclick=()=>{i=(i+items.length-1)%items.length;swap=false;inspect();};
  $("right").onclick=()=>{i=(i+1)%items.length;swap=false;inspect();};
  [...$("order").children].forEach((b,k)=>b.onclick=()=>{swap=!!k;inspect();});

  const labels=["Start to start","Pauses only","Coda lengths","Close in both orders"];
  const rules=[
    "Measure from the first click of one coda to the first click of the next coda by that whale. Compare the recorded order with the crossed order.",
    "From each period, subtract the length of its first coda. Another whale might still be calling in that gap.",
    "Keep only how long each click group lasts, from first click to last. Compare the lengths of the first and middle groups in each row.",
    "Keep only cases where both surrounding pairs would still start within a second, whichever way we order either whale’s intervals."
  ];
  function daysChart() {
    const fig=$("days"),w=fig.clientWidth;
    if(!w || !daily) return;
    fig.replaceChildren();
    fig.setAttribute("viewBox","0 0 "+w+" 224");
    const left=40,inc=(w-left-5)/13;
    const extent=Math.max(...daily.map(abs));
    const step=[10,20,25,50,100,150,200,250,300,400].find(v=>v*2>=extent);
    const lo=Math.floor(Math.min(0,...daily)/step),hi=Math.ceil(Math.max(0,...daily)/step);
    const Y=v=>17+156*(hi-v/step)/Math.max(hi-lo,1);
    for(let k=lo;k<=hi;k++) {
      line(fig,left,Y(k*step),w,Y(k*step),k===0?ink:soft);
      label(fig,left-6,Y(k*step)+4,String(k*step).replace("-","−"),"end");
    }
    for(const [j,x] of daily.entries()) {
      const a=left+(j+.5)*inc;
      const rect=svg(fig,"rect",{x:a-inc*.33,width:inc*.66,y:Math.min(Y(x),Y(0)),height:abs(Y(x)-Y(0)),fill:x<0?miss:mate});
      if(x===0) line(fig,a-inc*.25,Y(0),a+inc*.25,Y(0),ink,2);
      label(fig,a,196,j+1);
      svg(rect,"title",{},dayName(j+1)+", "+x.toFixed(1)+" ms");
    }
    label(fig,(left+w)/2,219,"Recording day");
    fig.setAttribute("aria-label","Difference in milliseconds by day. Positive is closer in recorded order. "+daily.map((x,i)=>dayName(i+1)+", "+x.toFixed(1)).join(". "));
  }
  function measure(k) {
    mode=k;
    const z=modes[k];
    $("rule").textContent=rules[k];
    selectButton("modes",k);
    const xx=items.filter(x=>x.day && (k!==3 || x.near));
    const byDay=Array.from({length:13},()=>new Map());
    for(const q of xx) {
      const h=byDay[q.day-1];
      if(!h.has(q.bout)) h.set(q.bout,[]);
      const [a,b]=difference(q,k);
      h.get(q.bout).push(b-a);
    }
    daily=byDay.map(table=>mean([...table.values()].map(mean)));
    const d=mean(daily);
    if(xx.length!==z.n || Math.abs(d-1000*(z.crossed-z.paired))>1e-5) throw Error("Coda clock disagreement");
    $("diff").textContent=Math.round(abs(d))+" ms";
    $("sense").textContent=(d>0?"closer":"further apart")+" in recorded order";
    const signed=v=>(v>=0?"+":"−")+Math.round(abs(v)*1000);
    $("limits").textContent="95% interval across days, "+signed(z.ci[0])+" to "+signed(z.ci[1])+" ms";
    $("size").textContent="Average mismatch over "+z.n+" comparisons in "+z.bouts+" exchanges. Each day counts equally. Within each day every exchange counts equally.";
    $("bars").replaceChildren();
    for(const [tag,value] of [["Recorded",z.paired],["Swapped",z.crossed]]) {
      const tr=el("div"),track=el("span",undefined,"track"),bar=el("b");
      bar.style.width=(100*value)+"%";
      track.append(bar);
      tr.append(el("span",tag),track,el("span",(value*1000).toFixed(1)+" ms"));
      $("bars").append(tr);
    }
    $("day-caption").textContent="Above zero means closer in the recorded order. "+daily.filter(x=>x>1e-7).length+" of 13 days favor it. Values in milliseconds.";
    daysChart();
  }
  labels.forEach((s,k)=>{
    const b=el("button",s);
    b.onclick=()=>measure(k);
    $("modes").append(b);
  });
  inspect();
  measure(mode);
  const observer=new ResizeObserver(()=>{timeline();daysChart();});
  observer.observe($("score"));
  observer.observe($("days"));
})();
