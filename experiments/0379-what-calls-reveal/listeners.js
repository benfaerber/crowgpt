"use strict";
(() => {
  const {$,el,tabulate,buttons,pct,delta,fmt,sum,mean,assert,color,frame}=noteTools();
  const {old,queries,paired,directions}=JSON.parse($("evidence").textContent).listeners;
  const pairName=i=>"Replay "+String(i+1).padStart(2,"0");
  const bird=i=>"Bird "+(i+1);
  const modeName={yoked:"Natural replay",fixed:"Fixed intervals",random:"Random intervals",
                  live:"Both live",swapped:"Unrelated",interactive:"Model",random_choice:"Model · random calls"};
  const scenes={...directions,live:directions.early.concat(directions.live)};
  const passes=([n,b,,lo])=>n>=25&&b>=8&&lo>0;
  const flag=rec=>rec.sides.filter(passes).length;
  const sceneKeys=["live","yoked","fixed","random","swapped","interactive","random_choice"];
  let scene="yoked";
  function drawEvidence() {
    const r=scenes[scene][+$("dr-pick").value];
    const [a,b]=r.sides;
    $("dr-setting").textContent=modeName[scene]+" · "+r.hours.toFixed(1)+" hours of observations";
    $("dr-result").textContent=["Neither side passed","Only "+(passes(a)?"A":"B")+" passed","Both sides passed"][flag(r)];
    tabulate("dr-values",[
      ["Starts matched",fmt(a[0]),fmt(b[0])],
      ["5 min blocks",fmt(a[1]),fmt(b[1])],
      ["Excess (pp)",delta(a[2]),delta(b[2])],
      ["Lower limit",delta(a[3]),delta(b[3])],
      ["Passed?",passes(a)?"Yes":"No",passes(b)?"Yes":"No"]
    ]);
    $("dr-real").textContent=scene==="live"?"Both sides were live birds.":
      scene==="swapped"?"These birds came from different sessions.":
      "Side "+"AB"[r.role]+" was the bird. Side "+"AB"[1-r.role]+" was "+
      (["interactive","random_choice"].includes(scene)?"a responsive model.":"a recording.");
  }
  function chooseScene(g,first=0) {
    scene=g;
    $("dr-pick").replaceChildren(...scenes[g].map((r,i)=>new Option(g==="yoked"?pairName(r.replay):"Session "+(i+1),i)));
    $("dr-pick").value=String(first);
    [...$("dr-matrix").querySelectorAll("button")].forEach((b,i)=>b.setAttribute("aria-pressed",String(sceneKeys[i]===g)));
    drawEvidence();
  }
  const head=el("div",undefined,"small");
  head.append(...["Setting","Both","One","None"].map(t=>el("span",t)));
  $("dr-matrix").append(head);
  for(const g of sceneKeys) {
    const counts=[2,1,0].map(n=>scenes[g].filter(r=>flag(r)===n).length);
    const option=el("button");
    option.append(...[modeName[g],...counts].map(t=>el("span",t)));
    option.onclick=()=>chooseScene(g);
    $("dr-matrix").append(option);
  }
  $("dr-pick").onchange=drawEvidence;
  chooseScene("yoked",2);

  function smooth(h,add=0) {
    const a=h.map(n=>n+add);
    const u=a.map((v,i)=>(a[i-1]??v)+2*v+(a[i+1]??v));
    assert(u.length===14 && sum(u)>0,"Invalid reference bins");
    return u.map(v=>v/sum(u));
  }
  const distance=(a,b)=>Math.hypot(...a.map((v,i)=>Math.sqrt(v)-Math.sqrt(b[i])));
  function profile(id,h,points) {
    const top=Math.max(.12,.04*Math.ceil(Math.max(...h.flat())/.04));
    const plot=frame(id,top,[100,800],w=>(w<350?[100,300,500,700]:[100,200,300,400,500,600,700,800]).map(v=>[v,v+(v===100?" ms":"")]));
    const {curve,point,label,rule,x,y}=plot;
    h.forEach((a,k)=>curve(a.flatMap((v,i)=>[[100+50*i,v],[150+50*i,v]]),k));
    points?.forEach((delay,j)=>{
      const index=bin(delay),t=delay/1000;
      const px=x(t);
      rule(px,y(0),px,y(top),j?color.b:color.a,1.4,j?"4 3":"none");
      label(px,j?20:10,(j?"B":"A"),j?color.b:color.a);
      point(t,h[j][index],j);
    });
  }
  const numFor=(mode,r)=>queries.filter(t=>t.mode===mode).indexOf(r)+1;
  const code=r=>r.mode==="yoked"?pairName(r.replay):modeName[r.mode]+" "+numFor(r.mode,r);
  const rankData=queries.map(r=>[0,1].map(k=>{
    const test=smooth(r.data[k]);
    const sorted=old.map((v,i)=>[i,distance(test,smooth(v[k]))]).sort((a,b)=>a[1]-b[1]);
    assert(sorted[r.ranks[k]-1][0]===r.bird,"Rank changed for "+code(r));
    return sorted;
  }));
  let current=queries.findIndex(r=>r.mode==="yoked"),method=0;
  const rankButtons=[];
  function shapes() {
    const row=queries[current],ref=+$("id-reference").value;
    const curves=[row.data[method],old[ref][method]];
    profile("id-shape",curves.map(v=>smooth(v)));
    $("id-count").textContent=curves.map(v=>fmt(sum(v))).join(" later and ")+" earlier delays. Each bin spans 50 ms.";
  }
  function showQuery(index) {
    current=index;
    rankButtons.forEach((b,i)=>b.setAttribute("aria-pressed",String(i===index)));
    const r=queries[index],order=rankData[index][method];
    $("id-trial").textContent=code(r)+" · "+bird(r.bird);
    $("id-winner").textContent="Rank "+r.ranks[method]+" of 21";
    $("id-explain").textContent=order[0][0]===r.bird?"The first choice was correct. Compare another candidate below.":
      bird(order[0][0])+" came first. Compare that profile with the actual bird’s.";
    $("id-reference").replaceChildren(...order.map(([i,d],pos)=>
      new Option((pos+1)+". "+bird(i)+(i===r.bird?" ✓":"")+" · "+d.toFixed(3),i)));
    $("id-reference").value=String(r.bird);
    shapes();
  }
  $("id-reference").onchange=shapes;
  for (const mode of ["yoked","fixed","random"]) {
    const box=el("div",undefined,"id-set");
    box.append(el("div",modeName[mode],"small"));
    const line=el("div");
    queries.forEach((r,k)=>{
      if(r.mode!==mode) return;
      const b=el("button");
      b.onclick=()=>showQuery(k);
      rankButtons[k]=b;
      line.append(b);
    });
    box.append(line);
    $("id-board").append(box);
  }
  buttons("id-rule",k=>{
    method=k;
    const perBird=new Map();
    let wins=0;
    queries.forEach((r,i)=>{
      const rank=r.ranks[k],b=rankButtons[i];
      if (!perBird.has(r.bird)) perBird.set(r.bird,[]);
      perBird.get(r.bird).push((21-rank)/20);
      if (rank===1) wins++;
      b.textContent=String(rank);
      b.className=rank===1?"first":"";
      b.setAttribute("aria-label",code(r)+", "+bird(r.bird)+", rank "+rank+" of 21");
    });
    const score=mean([...perBird.values()].map(mean));
    assert(wins===[9,0][k]&&Math.abs(score-[.7062777777777779,.5102777777777778][k])<1e-10,"Wrong identity tally");
    $("id-success").textContent=pct(score);
    $("id-detail").textContent=wins+" of 45 ranked first. "+(k?"Measure how quickly the other side followed this bird.":"Measure how quickly the bird answered the other side.");
    showQuery(current);
  });

  function bin(t){return Math.min(13,Math.floor((t-100000)/50000));}
  function answer(p,[t,u]) {
    const a=p[0][bin(t)]*p[1][bin(u)];
    const b=p[0][bin(u)]*p[1][bin(t)];
    const diff=Math.log(a)-Math.log(b);
    return Math.abs(diff)<1e-12 ? .5 : diff>0?1:0;
  }
  function onePair(r) {
    const hist=r.birds.map(b=>old[b][0]);
    const p=hist.map(v=>smooth(v,.5));
    const paired=[0,1].map(i=>{
      const h=Array(14).fill(0);
      for (const v of r.delays) h[bin(v[i])]++;
      return h;
    });
    const ok=[r.all,paired].map((bins,k)=>{
      const times=bins.map(v=>smooth(v));
      const loss=a=>sum(a.map((n,i)=>distance(smooth(hist[n]),times[i])));
      const gap=loss([1,0])-loss([0,1]);
      const res=Math.abs(gap)<1e-12 ? .5 : gap>0?1:0;
      assert(res===r.assign[k],"Full profile decision changed");
      return res;
    });
    const scores=r.delays.map(t=>answer(p,t));
    assert(scores.filter(v=>v===1).length===r.correct&&scores.filter(v=>v===.5).length===r.ties,"One-opening mismatch");
    return {...r,p,ok,scores,avg:mean(scores)};
  }
  const bothSets=[paired.live.map(onePair),paired.both_playbacks.map(onePair)];
  let mode=0,trial=0,opening=0;
  const delay=t=>(t/1000).toLocaleString("en-US",{maximumFractionDigits:3})+" ms";
  function trace(){
    const r=bothSets[mode][trial];
    profile("aa-distributions",r.p,r.delays[opening]);
  }
  function showOpening(k) {
    const r=bothSets[mode][trial];
    opening=k;
    $("aa-position").value=k+1;
    $("aa-back").disabled=k===0;
    $("aa-next").disabled=k===r.delays.length-1;
    $("aa-index").textContent=(k+1)+" / "+r.delays.length;
    const [a,b]=r.delays[k],s=r.scores[k];
    $("aa-x").textContent="A · "+delay(a);
    $("aa-y").textContent="B · "+delay(b);
    $("aa-names").textContent=bird(r.birds[0])+" and "+bird(r.birds[1]);
    $("aa-outcome").textContent=s===1?"Correct match":s===.5?"Tied":"Swapped names";
    const order=a===b?"They answered at the same delay.":bird(r.birds[Number(a>b)])+" answered sooner.";
    $("aa-assignment").textContent="A was "+bird(r.birds[0])+", B was "+bird(r.birds[1])+". "+order;
    tabulate("aa-score",r.p.map((p,i)=>[bird(r.birds[i]),pct(p[bin(a)],2),pct(p[bin(b)],2)]));
    $("aa-why").textContent="Each cell gives the chance of this delay bin in the earlier profile. "+
      (s===.5?"The two assignments score equally.":"Multiplying the two "+(s===1?"diagonal":"off-diagonal")+" values gives the higher score.");
    $("aa-tally").textContent=pct(r.avg)+" across these "+r.scores.length+" openings";
    $("aa-pair").textContent=r.correct+" right · "+(r.scores.length-r.correct-r.ties)+" wrong · "+r.ties+" tied. Using both profiles together "+
      (r.ok[0]?"worked":"failed")+" across all shared openings and "+
      (r.ok[1]?"worked":"failed")+" using joint replies alone.";
    trace();
  }
  function choosePair(k) {
    trial=k;
    const r=bothSets[mode][trial];
    $("aa-position").max=r.delays.length;
    const names=r.sessions.map((n,i)=>(i?"B":"A")+" · "+bird(r.birds[i])+" · "+(n===-1?"Live":pairName(n)));
    $("aa-key").replaceChildren(...names.map((v,i)=>{
      const tag=el("span");
      tag.append(el("i",undefined,i?"fn-dash":""),document.createTextNode(v));
      return tag;
    }));
    showOpening(0);
  }
  $("aa-position").oninput=e=>showOpening(+e.target.value-1);
  $("aa-back").onclick=()=>showOpening(opening-1);
  $("aa-next").onclick=()=>showOpening(opening+1);
  $("aa-trial").onchange=e=>choosePair(+e.target.value);
  buttons("aa-set",i=>{
    mode=i;
    const set=bothSets[i];
    $("aa-trial").replaceChildren(...set.map((r,j)=>
      new Option(bird(r.birds[0])+" / "+bird(r.birds[1])+" · "+r.scores.length+" calls",j)));
    const hits=[0,1].map(j=>sum(set.map(r=>r.ok[j]))+" / "+set.length);
    const detail=["All shared openings","Both birds replied","One opening at a time"];
    const total=sum(set.map(r=>r.scores.length));
    const explain=["Assign both profiles, using every reply.","Keep only the "+total+" openings answered by both.","Average the score for each of the "+set.length+" comparisons."];
    $("aa-summary").replaceChildren(...[...hits,pct(mean(set.map(r=>r.avg)))].map((v,j)=>{
      const cell=el("div");
      cell.append(el("h4",detail[j]),el("span",v,"number"),el("p",explain[j],"small"));
      return cell;
    }));
    choosePair(0);
  });
  const watch=new ResizeObserver(items=>{
    for (const item of items) if(item.contentRect.width>0) {
      if (item.target.id==="id-shape") shapes();
      else trace();
    }
  });
  watch.observe($("id-shape"));
  watch.observe($("aa-distributions"));
})();
