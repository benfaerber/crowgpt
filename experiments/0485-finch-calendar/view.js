(() => {
  "use strict";
  const el=id=>document.getElementById(id);
  const {rows,checks,credits}=JSON.parse(el("study").textContent);
  const solver=CalendarOrder;
  const letter=i=>"ABCDEFGHIJK"[i];
  const name=i=>String(i+1).padStart(2,"0");
  const linkName=(a,b)=>letter(a)+" → "+letter(b);
  const rate=x=>(100*x).toFixed(1)+"%";
  const signed=x=>(x>=0?"+":"−")+Math.abs(x*100).toFixed(1);
  const mark=(node,flag)=>node.setAttribute("aria-pressed",String(flag));
  const put=(id,text)=>el(id).textContent=text;
  function make(elem,text,cls){
    const n=document.createElement(elem);
    if(text!==undefined) n.textContent=text;
    if(cls) n.className=cls;
    return n;
  }
  function button(label,action){
    const b=make("button",label);
    b.type="button";
    b.addEventListener("click",action);
    return b;
  }
  function bar(p,cls){
    const wrap=make("span",undefined,"meter");
    const fill=make("i",undefined,cls);
    fill.style.width=(100*p)+"%";
    wrap.append(fill);
    wrap.setAttribute("aria-hidden","true");
    return wrap;
  }

  const methods={
    primary:"Only the bird’s errors. The previous target gets full weight, the one before it gets half, and so on.",
    symmetric:"Average how often A was mistaken for B with how often B was mistaken for A. This removes the direction of the error.",
    previous:"Give the previous task full weight and every earlier task zero. The error table stays the same.",
    adjusted:"Use the real dates to subtract the estimated effect of prior training. Restore each row’s total waits. This is a diagnostic check with extra information."
  };
  const cache=new Map();
  function solveBird({rates,adjusted,key},model){
    const matrix=model==="symmetric"
      ?rates.map((r,i)=>r.map((v,j)=>i===j?null:(v+rates[j][i])/2))
      :model==="adjusted"?adjusted:rates;
    const decay=model==="previous"?0:.5;
    // Do not pass the chronology or observations per cell into the search.
    const found=solver.solve(matrix,decay);
    const actual=solver.score(matrix,key,decay);
    const codes=found.order.map(k=>key.indexOf(k));
    const edges=found.alternatives.map((a,j)=>({
      j,a:found.order[j],b:found.order[j+1],ok:codes[j+1]===codes[j]+1,...a
    }));
    const hits=edges.filter(v=>v.ok).length;
    const pairs=codes.reduce((s,x,i)=>s+codes.slice(i+1).filter(y=>y>x).length,0);
    const sorted=edges.slice().sort((a,b)=>Math.round(b.margin*1e12)-Math.round(a.margin*1e12)||a.j-b.j);
    return {matrix,actual,edges,hits,pairs,sorted,...found};
  }
  function run(model){
    if(!cache.has(model)){
      const fit=rows.map(r=>solveBird(r,model));
      const sums=["hits","pairs"].map(k=>fit.reduce((s,v)=>s+v[k],0));
      if(!sums.every((v,i)=>v===checks[model][i])) throw Error("Browser result disagrees with enumeration.");
      cache.set(model,fit);
    }
    return cache.get(model);
  }

  let mode="primary", fits, bird=4, position=0, layout=1, inspect;
  const current=()=>fits[bird];
  const selected=()=>current().edges[position];
  const data=()=>rows[bird];
  const totalPairs=n=>n*(n-1)/2;
  function setMode(m){
    fits=run(m);
    mode=m;
    el("model").value=mode;
    put("mode-total",checks[m][0]+" / 119");
    put("mode-desc",methods[m]+" The order of "+checks[m][1]+" of 650 task pairs was correct.");
    Array.from(el("comparisons").children).forEach(b=>mark(b,b.value===m));
    el("birds").replaceChildren(...fits.map((v,i)=>{
      const b=button(name(i),()=>selectBird(i));
      const strip=make("span",undefined,"tiny");
      strip.setAttribute("aria-hidden","true");
      v.edges.forEach(t=>strip.append(make("i",undefined,t.ok?"hit":"")));
      const count=v.hits+" / "+v.edges.length;
      b.setAttribute("aria-label","Listener "+(i+1)+", "+v.hits+" of "+v.edges.length+" correct");
      b.append(strip,make("span",count,"small"));
      return b;
    }));
    selectBird(bird);
  }

  function selectBird(i){
    bird=i;
    const v=current(), n=v.order.length;
    Array.from(el("birds").children).forEach((b,j)=>mark(b,i===j));
    put("bird-title","Listener "+name(i)+" · "+v.hits+" of "+(n-1)+" links");
    put("pair-score",v.pairs+" of "+totalPairs(n)+" pairs in order");
    put("bird-subtitle",n+" tasks. The number beside each order is its score. Higher fits the error pattern better.");
    const raw=mode==="primary";
    const rank=data().rank;
    const desc=raw
      ?"The actual sequence came in at rank "+rank.toLocaleString("en-US")+" among "+data().orders.toLocaleString("en-US")+" possible orders."
      :"The actual order scores "+v.actual.toFixed(3)+" under this rule. Scores from different rules are on different scales.";
    put("key-score",desc+" "+(v.hits===n-1?"The reconstruction is exact.":"The highlighted tasks are the link selected below."));
    put("link-label","Listener "+name(i)+" · Predicted order");
    put("grid-context","Each row is a target. Each column is a call the bird heard. Numbers are percentages under “"+
       el("model").selectedOptions[0].textContent+"”.");
    el("pick").lastElementChild.disabled=v.hits===n-1;
    const max=Math.max(...v.edges.map(e=>e.margin),1e-12);
    el("margins").replaceChildren(...v.edges.map(e=>{
      const b=button(undefined,()=>choose(e.j));
      b.append(make("span",linkName(e.a,e.b)),make("span",e.ok?"✓":"×",e.ok?"stamp hit":"stamp miss"),
        bar(e.margin/max,e.ok?"hit":"miss"),make("span",e.margin.toFixed(3)));
      b.setAttribute("aria-label",linkName(e.a,e.b)+", "+(e.ok?"correct":"incorrect")+", loss "+e.margin.toFixed(3));
      return b;
    }));
    put("margin-note","Bar lengths are relative to the strongest link for this bird under this rule. Score loss is a measure of support, not a probability.");
    choose(v.sorted[0].j);
  }

  function chain(title,list,score,check){
    const e=selected();
    const wrap=make("div",undefined,"chain");
    const run=make("div",undefined,"run");
    run.style.setProperty("--slots",2*list.length-1);
    list.forEach((x,i)=>{
      if(i){
        const prev=list[i-1], yes=data().key.indexOf(x)===1+data().key.indexOf(prev);
        const arrow=make("i",check?(yes?"✓":"×"):"→",check?(yes?"hit":"miss"):"neutral");
        if(check && i===e.j+1) arrow.classList.add("focus");
        run.append(arrow);
      }
      run.append(make("b",letter(x),(x===e.a||x===e.b)?"pinned":""));
    });
    run.setAttribute("role","img");
    run.setAttribute("aria-label",list.map(letter).join(", "));
    wrap.append(make("span",title),make("span",score.toFixed(3),"score"),run);
    return wrap;
  }

  function choose(j){
    position=j;
    const v=current(), e=selected(), {key,n,rates}=data();
    const {a,b}=e;
    const title=linkName(a,b);
    const rank=v.sorted.indexOf(e)+1;
    inspect=[b,a];
    Array.from(el("margins").children).forEach((b,i)=>mark(b,i===j));
    el("chains").replaceChildren(chain("Predicted",v.order,v.score,true),chain("Actual",key,v.actual,false));
    put("selected-link","Selected link  "+title);
    put("position","Listener "+name(bird)+" · Link "+(j+1)+" · Rank "+rank+" of "+v.edges.length);
    put("why-title",title+(e.ok?" was right":" was wrong"));
    el("why-title").className=e.ok?"hit":"miss";
    const start=key.indexOf(a);
    const then=start===key.length-1?letter(a)+" was actually last.":"The next target after "+letter(a)+" was "+letter(key[start+1])+".";
    const count=n[b][a], waits=Math.round(count*rates[b][a]);
    put("why","When "+letter(b)+" was the target, the bird waited on "+waits+" of "+count+
      " unrewarded presentations of "+letter(a)+" ("+rate(rates[b][a])+"). "+then);
    el("comparison").replaceChildren(chain("Best order",v.order,v.score,false),
      chain("Best without "+title,e.order,e.score,false));
    put("strong","Forbid "+title+" and the best score falls by "+e.margin.toFixed(3)+". "+
      (mode==="primary"||mode==="previous"?"The selected cell uses the observed wait rate.":
       "The selected cell now uses "+rate(v.matrix[b][a])+" after the change to the table."));
    drawGrid();
  }

  function read(i,j,focus=false){
    inspect=[i,j];
    const {rates,n}=data();
    const x=current().matrix, k=x.length;
    const mean=x[i].reduce((s,v)=>s+(v||0),0)/(k-1);
    const off=x[i][j]-mean;
    const count=n[i][j],waits=Math.round(count*rates[i][j]);
    const cell=el("grid").querySelector('[data-i="'+i+'"][data-j="'+j+'"]');
    for(const b of el("grid").querySelectorAll("button")){
      mark(b,b===cell);
      b.tabIndex=b===cell?0:-1;
    }
    el("grid").querySelectorAll("span").forEach(s=>{
      s.classList.toggle("headmark",Number(s.dataset.row)===i||Number(s.dataset.col)===j);
    });
    put("cell-title","Target "+letter(i)+" · Heard "+letter(j));
    put("cell-text","On "+letter(i)+"’s last day the bird waited "+waits+" times out of "+
      count+" for "+letter(j)+". The observed rate was "+rate(rates[i][j])+".");
    const series=[["Selected rate",x[i][j]],["Row mean",mean],["Reverse direction",x[j][i]]];
    el("cell-rows").replaceChildren(...series.map(([title,value],id)=>{
      const row=make("div",undefined,"rate");
      row.append(make("span",title),bar(value,id?"muted":"hit"),make("span",rate(value)));
      return row;
    }));
    const lag=current().order.indexOf(i)-current().order.indexOf(j);
    const weight=lag>0?(mode==="previous"?+(lag===1):2**(1-lag)):0;
    put("cell-detail","Centered rate for "+linkName(j,i)+" is "+signed(off)+" percentage points. "+
      (weight?"In the predicted order it carries "+(weight===1?"full weight.":"weight 1/"+(1/weight)+"."):
         "It contributes zero to the predicted order.")+
      " The reverse cell asks how often the bird waited for "+letter(i)+" when "+letter(j)+" was the target.");
    const e=selected();
    el("follow").disabled=i===e.b&&j===e.a;
    if(focus) cell.focus({preventScroll:true});
  }

  function drawGrid(){
    const mat=current().matrix;
    const seq=[mat.map((_,i)=>i),current().order,data().key][layout];
    const g=el("grid");
    Array.from(el("sort").children).forEach((b,i)=>mark(b,layout===i));
    g.style.setProperty("--cells",seq.length+1);
    g.replaceChildren(make("span",""));
    for(const j of seq){
      const s=make("span",letter(j));
      s.dataset.col=j;
      g.append(s);
    }
    for(const [r,i] of seq.entries()){
      const s=make("span",letter(i));
      s.dataset.row=i;
      g.append(s);
      for(const [c,j] of seq.entries()){
        if(i===j){
          g.append(make("span","·","empty"));
          continue;
        }
        const value=mat[i][j];
        const b=button(String(Math.round(value*100)),()=>read(i,j));
        b.setAttribute("aria-label","Target "+letter(i)+", heard "+letter(j)+", rate "+rate(value));
        b.dataset.i=i;
        b.dataset.j=j;
        b.classList.toggle("dense",value>.74);
        b.classList.toggle("luminous",value>.418);
        b.style.setProperty("--weight",value*100+"%");
        b.addEventListener("keydown",event=>{
          const move={ArrowRight:[0,1],ArrowLeft:[0,-1],ArrowUp:[-1,0],ArrowDown:[1,0]}[event.key];
          if(!move) return;
          event.preventDefault();
          let y=r,x=c;
          do{
            y=(y+move[0]+seq.length)%seq.length;
            x=(x+move[1]+seq.length)%seq.length;
          }while(y===x);
          read(seq[y],seq[x],true);
        });
        g.append(b);
      }
    }
    read(...inspect);
  }

  function demo(){
    put("solution","");
    put("solve-note","");
    put("error","");
    el("solve-links").replaceChildren();
    try {
      const input=solver.parse(el("input").value);
      const out=solver.solve(input);
      put("solution",out.order.map(letter).join(" → "));
      put("solve-note","A is the first input row. Score "+out.score.toFixed(4)+". "+
        (out.tied?"Several orders tie. This is the first by letter.":"One order wins.")+
        " The score losses below show what happens when each link is forbidden.");
      out.alternatives.forEach((alt,j)=>{
        el("solve-links").append(make("span",linkName(out.order[j],out.order[j+1])+"   "+alt.margin.toFixed(4)));
      });
    }catch(e){
      put("error",e.message);
    }
  }

  const sample=el("input").value;
  el("model").onchange=e=>setMode(e.target.value);
  el("pick").children[0].onclick=()=>choose(current().sorted[0].j);
  el("pick").children[1].onclick=()=>choose(current().sorted.at(-1).j);
  el("pick").children[2].onclick=()=>{
    const edges=current().edges, n=edges.length;
    for(let k=1;k<=n;k++){
      const i=(position+k)%n;
      if(!edges[i].ok){choose(i);break;}
    }
  };
  Array.from(el("sort").children).forEach((b,i)=>b.onclick=()=>{layout=i;drawGrid();});
  el("reverse").onclick=()=>read(inspect[1],inspect[0]);
  el("follow").onclick=()=>read(selected().b,selected().a);
  el("solve").onclick=demo;
  el("load").onclick=()=>{
    el("input").value=data().rates.map(r=>r.join(",")).join("\n");
    demo();
  };
  el("example").onclick=()=>{el("input").value=sample;demo();};
  el("input").oninput=()=>{
    put("solution","Ready to search");
    put("solve-note","Use “Find the order” to run the original rule.");
    el("solve-links").replaceChildren();
    put("error","");
  };
  el("hard").onclick=()=>{bird=10;setMode("primary");};
  for(const opt of el("model").options){
    const m=opt.value, total=checks[m][0];
    const b=button(undefined,()=>{
      setMode(m);
      el("model").focus({preventScroll:true});
      el("calendar").scrollIntoView();
    });
    b.value=m;
    b.append(make("span",opt.textContent),bar(total/119,m==="primary"?"hit":"muted"),make("span",total+" / 119"));
    el("comparisons").append(b);
  }
  for(const [label,url] of credits){
    const a=make("a",label);
    a.href=url;
    a.rel="noreferrer";
    el("credits").append(a);
  }
  setMode("primary");
  demo();
})();

