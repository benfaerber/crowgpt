"use strict";
(() => {
  const {$,el,tabulate,buttons,sum,assert}=noteTools();
  const {crow,ravens,exchange:duet}=JSON.parse($("evidence").textContent);
  const sign=n=>n>0?"+"+n:n===0?"0":"−"+(-n);
  const ranks=[2,4,5],togs=[...$("cr-birds").children];
  const included=[true,true,true];
  let focus=crow.length-1;
  const margin=n=>n>0?n:1-n;
  const totals=r=>r.counts.map(ns=>sum(ns.map((x,i)=>included[i]?x:0)));
  const change=r=>totals(r)[1]-totals(r)[0];
  const right=r=>(change(r)>0)===(r.away===1);
  function trial(i){
    focus=i;
    const r=crow[i], [a,b]=totals(r);
    for(const x of $("cr-board").querySelectorAll("button"))x.setAttribute("aria-pressed",String(+x.value===i));
    $("cr-where").textContent="Flock "+r.flock+"  /  "+r.month;
    $("cr-who").textContent="Rank "+r.away+" was away";
    $("cr-change").textContent="From "+a+" to "+b+". The rule picks rank "+(b>a?1:3)+(right(r)?" correctly.":" in error.");
    const table=ranks.map((x,j)=>[x,...r.counts.map(z=>z[j])]);
    tabulate("cr-counts",[...table,["Total",...totals(r)]]);
    [...$("cr-counts").tBodies[0].rows].forEach((x,j)=>{
      x.className=j===3?"strong":included[j]?"":"dim";
      if(j<3&&!included[j])x.cells[0].textContent+=" (off)";
    });
    const k=margin(b-a);
    $("cr-fragile").textContent=(k===1?"A single counting error could change":k+" counting errors would be needed to change")+" this decision.";
    const v=r.counts.map(sum);
    $("cr-all").textContent="All three together went from "+v[0]+" to "+v[1]+" and then to "+v[2]+" after the bird returned.";
  }
  function select(){
    togs.forEach((node,j)=>{
      node.setAttribute("aria-pressed",String(included[j]));
      node.disabled=included[j]&&included.filter(Boolean).length===1;
    });
    $("cr-score").textContent=crow.filter(right).length+" / 11";
    const board=$("cr-board");
    board.replaceChildren(el("b","Trial"),el("span","Rank 1 away"),el("span","Rank 3 away"));
    let wins=0;
    for(const r of crow.filter(x=>x.away===1)){
      board.append(el("span",r.flock+" · "+r.month.slice(0,3)));
      const peer=crow.find(x=>x.flock===r.flock&&x.month===r.month&&x.away===3);
      if(peer)wins+=change(r)>change(peer)?1:change(r)===change(peer) ? .5 : 0;
      for(const item of [r,peer]){
        if(!item){board.append(el("span","—","small"));continue;}
        const yes=right(item),k=crow.indexOf(item);
        const x=el("button",(yes?"✓  ":"×  ")+sign(change(item)),yes?"hit":"miss");
        x.value=k;
        x.setAttribute("aria-controls","cr-trial");
        x.setAttribute("aria-label","Flock "+item.flock+" "+item.month+", rank "+item.away+" away, change "+sign(change(item))+", "+(yes?"correct":"wrong"));
        x.onclick=()=>trial(k);
        board.append(x);
      }
    }
    $("cr-paired").textContent="Give the larger change to the absence of rank 1. With this selection, that scores "+wins+" out of 5 within flock and month. A tie counts half.";
    const stable=crow.filter(x=>right(x)&&margin(change(x))>1).length;
    $("cr-error").textContent=stable+" of 11 decisions would still be correct with any one extra or missed sequence on either day. At zero change, one extra on the removal day reverses the answer.";
    trial(focus);
  }
  togs.forEach((x,i)=>x.onclick=()=>{included[i]=!included[i];select();});
  $("cr-reset").onclick=()=>{included.fill(true);select();};
  select();
  assert($("cr-score").textContent==="11 / 11","Crow totals");
  const rates=[];
  for (const [i,q] of ravens.entries()){
    for (const a of q.a)for (const b of q.b)rates.push({pair:i+1,a,b,ratio:a/b});
  }
  let pick=0;
  for(const [i,r] of rates.entries()){
    const node=el("button"), track=el("span",undefined,"track");
    track.append(el("b"));
    track.firstChild.style.width=100*r.ratio/13+"%";
    node.append(el("span","Pair "+r.pair),track,el("span",r.ratio.toFixed(2)+"×"),el("span"));
    node.onclick=()=>{pick=i;compare();};
    $("ra-ratios").append(node);
  }
  function compare(){
    const f=+$("ra-limit").value/100;
    $("ra-value").textContent=f.toFixed(2)+"×";
    $("ra-count").textContent=rates.filter(r=>r.ratio>f).length+" / 8";
    [...$("ra-ratios").children].forEach((x,i)=>{
      x.setAttribute("aria-pressed",String(pick===i));
      const win=rates[i].ratio>f;
      x.className=win?"hit":"";
      x.lastChild.textContent=win?"More":"Unclear";
      x.children[1].style.setProperty("--cut",100*f/13+"%");
    });
    const r=rates[pick];
    $("ra-pair").textContent="Pair "+r.pair+" · "+r.ratio.toFixed(3)+"×";
    tabulate("ra-rates",[["Victim’s kin only",r.a.toFixed(3)],["Attacker’s partner only",r.b.toFixed(3)]]);
    $("ra-explain").textContent=r.ratio>f?
      "Even the largest allowed difference in duration would leave a higher count with the victim’s kin present.":
      "The faster rate could come from a shorter encounter with just as many calls.";
  }
  $("ra-limit").oninput=compare;
  compare();
  assert($("ra-count").textContent==="5 / 8","Rate margins");

  const audio=$("ex-player"), range=$("ex-cut"), keys=["winter","nest"];
  let model=0,stop=null,tick=null,current=null;
  const letter=i=>duet.names[i][0];
  const predicted=i=>Number(duet[keys[model]][i]>+range.value);
  $("ex-picture").src=duet.image;
  audio.src=duet.audio;
  $("ex-speed").onchange=()=>{audio.defaultPlaybackRate=+$("ex-speed").value;audio.playbackRate=audio.defaultPlaybackRate;};
  const listen=()=>{
    audio.play().catch(e=>{if(e.name!=="AbortError")$("ex-now").textContent="Audio unavailable. Use a browser with WAV support.";});
  };
  $("ex-whole").onclick=()=>{stop=null;audio.currentTime=0;listen();};
  for(const [i,[s,t]] of duet.segments.entries()){
    const bar=el("i");
    bar.style.left=(100*s/duet.length)+"%";
    bar.style.width=100*(t-s)/duet.length+"%";
    bar.className=duet.labels[i]?"second":"";
    $("ex-lines").append(bar);
    const play=el("button");
    play.append(el("span",String(i+1)),el("b",letter(duet.labels[i])),el("strong"));
    play.onclick=()=>{
      audio.pause();
      stop=t;
      audio.currentTime=s;
      listen();
    };
    $("ex-calls").append(play);
  }
  function showTime(){
    const time=audio.currentTime;
    if(stop!==null&&time>=stop){stop=null;audio.pause();}
    $("ex-playhead").style.left=100*time/duet.length+"%";
    const active=duet.segments.findIndex(([a,b])=>a<=time+.0001&&b>time);
    if(active!==current){
      current=active;
      [...$("ex-calls").children].forEach((x,i)=>x.classList.toggle("now",i===active));
      $("ex-now").textContent=active<0?"Call number · Observer · Model (underlined if wrong)":"Call "+(active+1)+" · Observer "+duet.names[duet.labels[active]]+" · Model "+duet.names[predicted(active)];
    }
  }
  const frame=()=>{showTime();if(!audio.paused)tick=requestAnimationFrame(frame);};
  audio.addEventListener("play",()=>{cancelAnimationFrame(tick);frame();});
  audio.addEventListener("pause",()=>{cancelAnimationFrame(tick);showTime();});
  audio.addEventListener("seeked",showTime);
  audio.addEventListener("ended",()=>{stop=null;showTime();});
  function evaluate(){
    const cutoff=+range.value;
    const scores=duet[keys[model]];
    const right=duet.labels.filter((v,i)=>predicted(i)===v).length;
    let better=0;
    $("ex-scatter").replaceChildren();
    for (const k of [0,1]){
      const lane=el("div"),band=el("div");
      lane.append(el("span",duet.names[k]),band);
      band.style.setProperty("--cutoff",100*(cutoff+9)/11+"%");
      scores.forEach((s,i)=>{
        if(duet.labels[i]!==k)return;
        const point=el("i");
        point.style.left=100*(s+9)/11+"%";
        point.style.top=(9+13*(duet.labels.slice(0,i).filter(v=>v===k).length%3))+"px";
        band.append(point);
        if(k===1)better+=scores.filter((x,j)=>!duet.labels[j]&&x<s).length;
      });
      $("ex-scatter").append(lane);
    }
    [...$("ex-calls").children].forEach((b,i)=>{
      const who=predicted(i),ok=who===duet.labels[i];
      b.classList.toggle("miss",!ok);
      b.lastChild.textContent=letter(who);
      b.setAttribute("aria-label","Replay call "+(i+1)+". Observer "+duet.names[duet.labels[i]]+", model "+duet.names[who]+(ok?", correct":", wrong"));
    });
    $("ex-key").textContent="Left of line · "+duet.names[0]+"     /     Right · "+duet.names[1];
    $("ex-value").textContent=cutoff.toFixed(1);
    $("ex-source").textContent=(model?"Nesting":"Winter")+" recordings"+(cutoff===0?" · Original rule":" · Adjusted rule");
    $("ex-hit").textContent=right+" / 18";
    $("ex-summary").textContent="Of nine calls each, "+duet.names.map((name,i)=>duet.labels.filter((v,j)=>v===i&&v===predicted(j)).length+" were correct for "+name).join(" and ")+".";
    $("ex-paired").textContent="Give the model one call of each bird. It paired both names correctly in "+better+" of 81 comparisons, regardless of the cutoff. All 81 reuse the same 18 calls.";
    current=null;
    showTime();
  }
  $("ex-presets").firstElementChild.onclick=()=>{range.value=0;evaluate();};
  $("ex-presets").lastElementChild.onclick=()=>{
    let best=-1,options=[];
    for(let i=-90;i<=20;i++){
      const right=duet.labels.filter((v,j)=>Number(duet[keys[model]][j]>i/10)===v).length;
      if(right>best){best=right;options=[];}
      if(right===best)options.push(i/10);
    }
    range.value=options[Math.floor(options.length/2)];evaluate();
  };
  range.oninput=evaluate;
  buttons("ex-rule",i=>{
    model=i;
    range.value=0;
    $("ex-desc").textContent=(i?"Other nesting days trained the main model.":"The winter model learned each female’s voice before the nesting recordings.")+" Each dot below is one call, grouped by observer. The model assigns the name based on which side of the line the dot falls.";
    evaluate();
  });
})();
